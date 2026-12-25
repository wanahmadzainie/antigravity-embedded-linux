#!/usr/bin/env python3
"""Validate Git commit messages against Linux kernel submission rules.

Supports both Git commit-msg hook invocation (single message file path) and
revision-range inspection (--git <rev-range>) using only the Python 3 standard
library.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import difflib
from pathlib import Path
import re
import subprocess
import sys


SUBJECT_WARN_LEN = 50
SUBJECT_MAX_LEN = 75
BODY_WARN_LEN = 72
BODY_MAX_LEN = 75

# Git scissors cut-line (e.g. "# ------------------------ >8 ------------------------")
SCISSORS_RE = re.compile(r"^#\s*-+\s*>8\s*-+\s*$")

# Auto-generated Git subjects skipped unless --strict is enabled
AUTO_GENERATED_RE = re.compile(
    r"^(?:Merge\s+|Revert\s+|fixup!\s+|squash!\s+|amend!\s+)"
)

# Subsystem prefix: one or more "<token>: " segments followed by a non-empty summary.
# Disallows spaces inside subsystem tokens so prose sentences with colons fail.
SUBSYSTEM_SEG = r"[A-Za-z0-9][A-Za-z0-9._/+-]*"
SUBJECT_PREFIX_RE = re.compile(rf"^(?:{SUBSYSTEM_SEG}: )+\S")
SUBJECT_NO_SPACE_RE = re.compile(rf"^(?:{SUBSYSTEM_SEG}:)+\S")

# Body line wrapping exemptions
URL_RE = re.compile(r"https?://\S+")
COMMIT_REF_RE = re.compile(r'\bcommit\s+[0-9a-fA-F]{12,40}\s+\(".*?"\)')

# Generic RFC-822-style trailer line at column 0
TRAILER_LINE_RE = re.compile(r"^([A-Za-z][A-Za-z0-9-]*):(.*)$")

# Canonical Linux kernel trailer names (lowercase -> exact expected casing)
CANONICAL_TRAILERS: dict[str, str] = {
    "signed-off-by": "Signed-off-by",
    "co-developed-by": "Co-developed-by",
    "reviewed-by": "Reviewed-by",
    "acked-by": "Acked-by",
    "tested-by": "Tested-by",
    "reported-by": "Reported-by",
    "suggested-by": "Suggested-by",
    "helped-by": "Helped-by",
    "debugged-by": "Debugged-by",
    "fixes": "Fixes",
    "link": "Link",
    "closes": "Closes",
    "cc": "Cc",
}

# Common misspellings and non-standard variants (lowercase -> canonical name)
TRAILER_TYPOS: dict[str, str] = {
    "sign-off-by": "Signed-off-by",
    "signed-by": "Signed-off-by",
    "signed-of-by": "Signed-off-by",
    "signedoff-by": "Signed-off-by",
    "signoff-by": "Signed-off-by",
    "co-develop-by": "Co-developed-by",
    "codeveloped-by": "Co-developed-by",
    "co-authored-by": "Co-developed-by",
    "review-by": "Reviewed-by",
    "reveiwed-by": "Reviewed-by",
    "ack-by": "Acked-by",
    "acknowledged-by": "Acked-by",
    "test-by": "Tested-by",
    "report-by": "Reported-by",
    "suggest-by": "Suggested-by",
    "close": "Closes",
    "links": "Link",
    "fix": "Fixes",
}

# Other recognized non-kernel-core trailers accepted without typo warnings
EXTRA_KNOWN_TRAILERS = frozenset(
    {
        "buglink",
        "change-id",
        "message-id",
        "base-commit",
        "prerequisite-patch-id",
        "depends-on",
    }
)

STRICT_IDENTITY_TRAILERS = frozenset({"Signed-off-by", "Co-developed-by"})
OPTIONAL_COMMENT_IDENTITY_TRAILERS = frozenset(
    {"Reviewed-by", "Acked-by", "Tested-by", "Suggested-by", "Helped-by", "Debugged-by"}
)

# Identity: Full Name <email@domain.tld>
IDENTITY_RE = re.compile(
    r"^([^<>\s][^<>]*?)\s+<([^<>\s@]+@[^<>\s@]+\.[^<>\s@]+)>$"
)
IDENTITY_WITH_COMMENT_RE = re.compile(
    r"^([^<>\s][^<>]*?)\s+<([^<>\s@]+@[^<>\s@]+\.[^<>\s@]+)>(?:\s+#.*)?$"
)
BARE_EMAIL_RE = re.compile(r"^<?([^<>\s@]+@[^<>\s@]+\.[^<>\s@]+)>?(?:\s+#.*)?$")

# Fixes: <12+-char lowercase hex> ("<subject>")
FIXES_VALID_RE = re.compile(r'^([0-9a-f]{12,40}) \("(.+)"\)$')
FIXES_SHA_PREFIX_RE = re.compile(r"^([0-9a-fA-F]+)(?:\s+(.*))?$")


@dataclass(frozen=True)
class Issue:
    severity: str  # "ERROR" or "WARNING"
    line: int
    rule: str
    message: str
    fix: str
    snippet: str = ""


@dataclass(frozen=True)
class ValidationResult:
    source: str
    skipped: bool
    skip_reason: str
    issues: tuple[Issue, ...]

    @property
    def errors(self) -> list[Issue]:
        return [i for i in self.issues if i.severity == "ERROR"]

    @property
    def warnings(self) -> list[Issue]:
        return [i for i in self.issues if i.severity == "WARNING"]

    def failed(self, strict: bool = False) -> bool:
        if self.errors:
            return True
        return strict and bool(self.warnings)


def normalize_identity(name: str, email: str) -> tuple[str, str]:
    clean_name = re.sub(r"\s+", " ", name.strip())
    return (clean_name, email.strip().lower())


def strip_comments_and_scissors(raw_message: str) -> list[tuple[int, str]]:
    """Strip scissors cut-line, diff below it, and '#' comment lines.

    Returns a list of (1-based original line number, line text) tuples with
    trailing blank lines removed.
    """
    kept: list[tuple[int, str]] = []
    for lineno, line in enumerate(raw_message.splitlines(), start=1):
        if SCISSORS_RE.match(line):
            break
        if line.startswith("#"):
            continue
        kept.append((lineno, line))

    while kept and kept[-1][1].strip() == "":
        kept.pop()

    return kept


def is_trailer_candidate(line: str, require_value_for_short_keys: bool = True) -> bool:
    """Return True if a column-0 line looks like a Git/kernel trailer."""
    if not line or line[0].isspace():
        return False
    match = TRAILER_LINE_RE.match(line)
    if not match:
        return False
    key_lower = match.group(1).lower()
    rest = match.group(2)

    if key_lower.endswith("-by"):
        return True
    if key_lower in TRAILER_TYPOS and TRAILER_TYPOS[key_lower].endswith("-by"):
        return True
    if key_lower in CANONICAL_TRAILERS or key_lower in TRAILER_TYPOS or key_lower in EXTRA_KNOWN_TRAILERS:
        if not require_value_for_short_keys:
            return True
        return bool(rest.strip())
    return False


def is_body_line_exempt(line: str) -> bool:
    """Return True if a body line is exempt from 72/75-char prose wrapping."""
    if line[0].isspace():
        return True
    if URL_RE.search(line):
        return True
    if COMMIT_REF_RE.search(line):
        return True
    if is_trailer_candidate(line):
        return True
    return False


def split_body_and_trailers(
    post_subject: list[tuple[int, str]],
) -> tuple[list[tuple[int, str]], list[tuple[int, str]], int]:
    """Split lines after the subject into (body_lines, trailer_lines, sep_blanks).

    Scans backward from the end of the message to identify the trailer block,
    including any blank lines accidentally placed between trailers and any
    indented continuation lines immediately following a trailer (such as a
    wrapped Fixes: line).
    """
    if not post_subject:
        return [], [], 0

    n = len(post_subject)

    def is_continuation_of_trailer(idx: int) -> bool:
        """Check if post_subject[idx] is an indented continuation of a trailer."""
        text = post_subject[idx][1]
        if not text or not text[0].isspace() or not text.strip():
            return False
        j = idx - 1
        while j >= 0 and post_subject[j][1].strip() != "" and post_subject[j][1][0].isspace():
            j -= 1
        return j >= 0 and is_trailer_candidate(post_subject[j][1])

    # Walk backward across trailer lines, blank lines between trailers, and
    # indented continuation lines attached to a trailer.
    trailer_start: int | None = None
    i = n - 1
    while i >= 0:
        text = post_subject[i][1]
        if text.strip() == "":
            # Only absorb blank lines if another trailer precedes them.
            j = i - 1
            while j >= 0 and post_subject[j][1].strip() == "":
                j -= 1
            if j >= 0 and (is_trailer_candidate(post_subject[j][1]) or is_continuation_of_trailer(j)):
                i -= 1
                continue
            break
        if is_trailer_candidate(text) or is_continuation_of_trailer(i):
            trailer_start = i
            i -= 1
            continue
        break

    if trailer_start is None:
        return post_subject, [], 0

    trailer_block = post_subject[trailer_start:]

    # Count blank lines strictly between the end of the body (or subject) and
    # the first trailer line.
    sep_end = trailer_start
    sep_start = sep_end
    while sep_start > 0 and post_subject[sep_start - 1][1].strip() == "":
        sep_start -= 1
    sep_blanks = sep_end - sep_start
    body_lines = post_subject[:sep_start]

    return body_lines, trailer_block, sep_blanks


def validate_fixes_value(lineno: int, raw_line: str, value: str, issues: list[Issue]) -> None:
    if FIXES_VALID_RE.match(value):
        return

    sha_m = FIXES_SHA_PREFIX_RE.match(value)
    if sha_m:
        sha = sha_m.group(1)
        if any(c.isupper() for c in sha):
            issues.append(
                Issue(
                    severity="ERROR",
                    line=lineno,
                    rule="trailer-fixes-format",
                    message=f"Fixes: commit hash '{sha}' must use lowercase hexadecimal characters",
                    fix="Generate with: git log -1 --abbrev=12 --format='Fixes: %h (\"%s\")'",
                    snippet=raw_line,
                )
            )
            return
        if len(sha) < 12:
            issues.append(
                Issue(
                    severity="ERROR",
                    line=lineno,
                    rule="trailer-fixes-format",
                    message=f"Fixes: commit hash '{sha}' is too short ({len(sha)} chars, minimum 12)",
                    fix="Use at least 12 lowercase hex chars: git log -1 --abbrev=12 --format='Fixes: %h (\"%s\")'",
                    snippet=raw_line,
                )
            )
            return
        if len(sha) > 40:
            issues.append(
                Issue(
                    severity="ERROR",
                    line=lineno,
                    rule="trailer-fixes-format",
                    message=f"Fixes: commit hash '{sha}' exceeds 40 hex characters",
                    fix="Use a 12-to-40 character lowercase hex commit hash",
                    snippet=raw_line,
                )
            )
            return

    issues.append(
        Issue(
            severity="ERROR",
            line=lineno,
            rule="trailer-fixes-format",
            message="Malformed Fixes: trailer",
            fix='Use a single unwrapped line: Fixes: <12+-char lowercase hex> ("<subject>")',
            snippet=raw_line,
        )
    )


def validate_message(raw_message: str, source: str = "<commit>", strict: bool = False) -> ValidationResult:
    """Validate a single commit message string against Linux kernel rules."""
    lines = strip_comments_and_scissors(raw_message)
    issues: list[Issue] = []

    if not lines:
        issues.append(
            Issue(
                severity="ERROR",
                line=1,
                rule="subject-empty",
                message="Commit message is empty",
                fix="Provide a subject line in the form '<subsystem>: <summary>' and a Signed-off-by: trailer.",
            )
        )
        return ValidationResult(source=source, skipped=False, skip_reason="", issues=tuple(issues))

    subj_lineno, subject = lines[0]

    # Check empty first line (leading blank lines before content)
    if not subject.strip():
        issues.append(
            Issue(
                severity="ERROR",
                line=subj_lineno,
                rule="subject-empty",
                message="Subject line (line 1) must not be empty",
                fix="Start the commit message on line 1 with '<subsystem>: <summary>'.",
            )
        )
        return ValidationResult(source=source, skipped=False, skip_reason="", issues=tuple(issues))

    # Skip auto-generated commits cleanly unless --strict is requested
    if not strict and AUTO_GENERATED_RE.match(subject):
        prefix = subject.split()[0]
        return ValidationResult(
            source=source,
            skipped=True,
            skip_reason=f"auto-generated '{prefix}' commit",
            issues=(),
        )

    # 1. Subject line checks
    if subject[0].isspace():
        issues.append(
            Issue(
                severity="ERROR",
                line=subj_lineno,
                rule="subject-leading-space",
                message="Subject line must not start with whitespace",
                fix="Remove leading whitespace from line 1.",
                snippet=subject,
            )
        )

    if not SUBJECT_PREFIX_RE.match(subject.lstrip()):
        if SUBJECT_NO_SPACE_RE.match(subject.lstrip()):
            fix_msg = "Add a single space after ':' in '<subsystem>: <summary>'."
        else:
            fix_msg = "Prefix subject with '<subsystem>: <summary>' (e.g., 'arm64: dts: ...' or 'drm/accel: ...')."
        issues.append(
            Issue(
                severity="ERROR",
                line=subj_lineno,
                rule="subject-prefix",
                message="Subject line is missing a valid '<subsystem>: <summary>' prefix",
                fix=fix_msg,
                snippet=subject,
            )
        )

    subj_len = len(subject)
    if subj_len > SUBJECT_MAX_LEN:
        issues.append(
            Issue(
                severity="ERROR",
                line=subj_lineno,
                rule="subject-length",
                message=f"Subject line is {subj_len} characters (hard limit: {SUBJECT_MAX_LEN})",
                fix=f"Shorten the subject line to <= {SUBJECT_WARN_LEN} chars (must be <= {SUBJECT_MAX_LEN}).",
                snippet=subject,
            )
        )
    elif subj_len > SUBJECT_WARN_LEN:
        issues.append(
            Issue(
                severity="WARNING",
                line=subj_lineno,
                rule="subject-length",
                message=f"Subject line is {subj_len} characters (recommended <= {SUBJECT_WARN_LEN})",
                fix=f"Consider shortening the subject line to <= {SUBJECT_WARN_LEN} chars.",
                snippet=subject,
            )
        )

    if subject.rstrip().endswith("."):
        issues.append(
            Issue(
                severity="ERROR",
                line=subj_lineno,
                rule="subject-trailing-period",
                message="Subject line must not end with a trailing period",
                fix="Remove the trailing '.' from the subject line.",
                snippet=subject,
            )
        )

    # Line 2 blank-line check whenever body or trailer block is present
    has_missing_line2_blank = False
    if len(lines) > 1:
        line2_no, line2_text = lines[1]
        if line2_text.strip() != "":
            has_missing_line2_blank = True
            issues.append(
                Issue(
                    severity="ERROR",
                    line=line2_no,
                    rule="subject-blank-line",
                    message="Missing blank line after subject line",
                    fix="Insert an empty line on line 2 between the subject and body/trailers.",
                    snippet=line2_text,
                )
            )

    # Split remaining lines (everything after subject) into body and trailer block
    post_subject = lines[1:]
    body_lines, trailer_block, sep_blanks = split_body_and_trailers(post_subject)

    # Drop the single separator blank line right after the subject from body_lines
    body_check_lines = body_lines
    if body_check_lines and body_check_lines[0][1].strip() == "":
        body_check_lines = body_check_lines[1:]
    has_body = any(text.strip() != "" for _, text in body_check_lines)

    # 2. Body wrapping checks (also catch malformed/wrapped Fixes: left in body)
    for lineno, text in body_check_lines:
        if not text.strip():
            continue
        body_trailer_m = TRAILER_LINE_RE.match(text) if not text[0].isspace() else None
        if body_trailer_m and body_trailer_m.group(1).lower() == "fixes" and body_trailer_m.group(2).strip():
            if body_trailer_m.group(1) != "Fixes":
                issues.append(
                    Issue(
                        severity="ERROR",
                        line=lineno,
                        rule="trailer-casing",
                        message=f"Incorrect trailer casing '{body_trailer_m.group(1)}:' (expected 'Fixes:')",
                        fix=f"Change '{body_trailer_m.group(1)}:' to 'Fixes:'.",
                        snippet=text,
                    )
                )
            validate_fixes_value(lineno, text, body_trailer_m.group(2).strip(), issues)
            continue
        if is_body_line_exempt(text):
            continue
        line_len = len(text)
        if line_len > BODY_MAX_LEN:
            issues.append(
                Issue(
                    severity="ERROR",
                    line=lineno,
                    rule="body-line-length",
                    message=f"Body line is {line_len} characters (hard limit: {BODY_MAX_LEN})",
                    fix=f"Wrap prose lines at <= {BODY_WARN_LEN} chars (hard limit {BODY_MAX_LEN}).",
                    snippet=text,
                )
            )
        elif line_len > BODY_WARN_LEN:
            issues.append(
                Issue(
                    severity="WARNING",
                    line=lineno,
                    rule="body-line-length",
                    message=f"Body line is {line_len} characters (recommended <= {BODY_WARN_LEN})",
                    fix=f"Consider wrapping prose lines at <= {BODY_WARN_LEN} chars.",
                    snippet=text,
                )
            )

    # 3. Trailer block checks
    if not trailer_block:
        last_lineno = lines[-1][0]
        issues.append(
            Issue(
                severity="ERROR",
                line=last_lineno,
                rule="trailer-missing-sob",
                message="Missing required Signed-off-by: DCO trailer",
                fix="Add 'Signed-off-by: Full Name <email@domain>' (e.g., via 'git commit -s').",
            )
        )
        return ValidationResult(source=source, skipped=False, skip_reason="", issues=tuple(issues))

    first_trailer_lineno = trailer_block[0][0]
    if has_body:
        if sep_blanks != 1:
            issues.append(
                Issue(
                    severity="ERROR",
                    line=first_trailer_lineno,
                    rule="trailer-separation",
                    message=(
                        f"Expected exactly 1 blank line before trailer block (found {sep_blanks})"
                    ),
                    fix="Separate the commit body and trailer block with exactly one blank line.",
                    snippet=trailer_block[0][1],
                )
            )
    else:
        # No body: subject -> blank line -> trailers. If line 2 blank was already
        # reported missing (sep_blanks == 0), avoid duplicating the same error.
        if sep_blanks > 1:
            issues.append(
                Issue(
                    severity="ERROR",
                    line=first_trailer_lineno,
                    rule="trailer-separation",
                    message=(
                        f"Expected exactly 1 blank line before trailer block (found {sep_blanks})"
                    ),
                    fix="Use exactly one blank line between the subject and the trailer block.",
                    snippet=trailer_block[0][1],
                )
            )
        elif sep_blanks == 0 and not has_missing_line2_blank:
            issues.append(
                Issue(
                    severity="ERROR",
                    line=first_trailer_lineno,
                    rule="trailer-separation",
                    message="Expected exactly 1 blank line before trailer block (found 0)",
                    fix="Insert a single blank line before the trailer block.",
                    snippet=trailer_block[0][1],
                )
            )

    sob_identities: set[tuple[str, str]] = set()
    sob_emails: dict[str, str] = {}
    saw_sob_line = False
    co_developed: list[tuple[int, str, str, str]] = []  # (lineno, raw_line, name, email)

    for lineno, text in trailer_block:
        if text.strip() == "":
            issues.append(
                Issue(
                    severity="ERROR",
                    line=lineno,
                    rule="trailer-blank-line",
                    message="Blank line is not allowed inside the trailer block",
                    fix="Remove blank lines between trailers so all trailers form one contiguous block.",
                )
            )
            continue

        if text[0].isspace():
            issues.append(
                Issue(
                    severity="ERROR",
                    line=lineno,
                    rule="trailer-wrapped",
                    message="Wrapped/indented continuation line is not allowed in trailer block",
                    fix="Keep each trailer (including Fixes:) on a single unwrapped line.",
                    snippet=text,
                )
            )
            continue

        match = TRAILER_LINE_RE.match(text)
        if not match:
            issues.append(
                Issue(
                    severity="ERROR",
                    line=lineno,
                    rule="trailer-syntax",
                    message="Malformed trailer line",
                    fix="Format trailers as '<Tag>: <value>' without indentation.",
                    snippet=text,
                )
            )
            continue

        raw_key, raw_rest = match.group(1), match.group(2)
        key_lower = raw_key.lower()

        # Validate trailer spelling and casing
        canonical_key: str | None = None
        if key_lower in CANONICAL_TRAILERS:
            canonical_key = CANONICAL_TRAILERS[key_lower]
            if raw_key != canonical_key:
                issues.append(
                    Issue(
                        severity="ERROR",
                        line=lineno,
                        rule="trailer-casing",
                        message=f"Incorrect trailer casing '{raw_key}:' (expected '{canonical_key}:')",
                        fix=f"Change '{raw_key}:' to '{canonical_key}:'.",
                        snippet=text,
                    )
                )
        elif key_lower in TRAILER_TYPOS:
            suggested = TRAILER_TYPOS[key_lower]
            canonical_key = suggested
            issues.append(
                Issue(
                    severity="ERROR",
                    line=lineno,
                    rule="trailer-spelling",
                    message=f"Misspelled/non-standard trailer '{raw_key}:' (expected '{suggested}:')",
                    fix=f"Replace '{raw_key}:' with '{suggested}:'.",
                    snippet=text,
                )
            )
        elif key_lower in EXTRA_KNOWN_TRAILERS:
            canonical_key = raw_key
        elif key_lower.endswith("-by"):
            close = difflib.get_close_matches(
                key_lower, [k for k in CANONICAL_TRAILERS if k.endswith("-by")], n=1, cutoff=0.6
            )
            if close:
                suggested = CANONICAL_TRAILERS[close[0]]
                issues.append(
                    Issue(
                        severity="ERROR",
                        line=lineno,
                        rule="trailer-spelling",
                        message=f"Misspelled trailer '{raw_key}:' (did you mean '{suggested}:'?)",
                        fix=f"Replace '{raw_key}:' with '{suggested}:'.",
                        snippet=text,
                    )
                )
            else:
                issues.append(
                    Issue(
                        severity="WARNING",
                        line=lineno,
                        rule="trailer-unknown",
                        message=f"Unrecognized trailer '{raw_key}:'",
                        fix="Use a standard kernel trailer (Signed-off-by, Reviewed-by, Acked-by, Tested-by, Reported-by, Suggested-by, Co-developed-by).",
                        snippet=text,
                    )
                )

        # Validate space after colon and non-empty value
        if not raw_rest.strip():
            issues.append(
                Issue(
                    severity="ERROR",
                    line=lineno,
                    rule="trailer-empty-value",
                    message=f"Trailer '{raw_key}:' has an empty value",
                    fix=f"Provide a valid value after '{canonical_key or raw_key}: '.",
                    snippet=text,
                )
            )
            continue

        if not raw_rest.startswith(" ") or raw_rest.startswith("  "):
            issues.append(
                Issue(
                    severity="ERROR",
                    line=lineno,
                    rule="trailer-spacing",
                    message=f"Trailer '{raw_key}:' must have a single space after ':'",
                    fix=f"Format as '{canonical_key or raw_key}: {raw_rest.strip()}'.",
                    snippet=text,
                )
            )
            value = raw_rest.strip()
        else:
            value = raw_rest[1:]

        # Trailer-specific value validation
        if canonical_key == "Fixes":
            validate_fixes_value(lineno, text, value, issues)
        elif canonical_key in STRICT_IDENTITY_TRAILERS:
            if canonical_key == "Signed-off-by":
                saw_sob_line = True
            id_m = IDENTITY_RE.match(value)
            if not id_m:
                issues.append(
                    Issue(
                        severity="ERROR",
                        line=lineno,
                        rule="trailer-identity",
                        message=f"Invalid {canonical_key}: identity format",
                        fix=f"Use '{canonical_key}: Full Name <email@domain>'.",
                        snippet=text,
                    )
                )
            else:
                name, email = id_m.group(1), id_m.group(2)
                if canonical_key == "Signed-off-by":
                    norm = normalize_identity(name, email)
                    sob_identities.add(norm)
                    sob_emails[norm[1]] = norm[0]
                elif canonical_key == "Co-developed-by":
                    co_developed.append((lineno, text, name, email))
        elif canonical_key in OPTIONAL_COMMENT_IDENTITY_TRAILERS:
            if not IDENTITY_WITH_COMMENT_RE.match(value):
                issues.append(
                    Issue(
                        severity="ERROR",
                        line=lineno,
                        rule="trailer-identity",
                        message=f"Invalid {canonical_key}: identity format",
                        fix=f"Use '{canonical_key}: Full Name <email@domain>'.",
                        snippet=text,
                    )
                )
        elif canonical_key == "Reported-by":
            if not (IDENTITY_WITH_COMMENT_RE.match(value) or BARE_EMAIL_RE.match(value)):
                issues.append(
                    Issue(
                        severity="ERROR",
                        line=lineno,
                        rule="trailer-identity",
                        message="Invalid Reported-by: identity format",
                        fix="Use 'Reported-by: Full Name <email@domain>'.",
                        snippet=text,
                    )
                )
        elif canonical_key in ("Link", "Closes"):
            if not value.startswith(("http://", "https://")):
                issues.append(
                    Issue(
                        severity="WARNING",
                        line=lineno,
                        rule="trailer-url",
                        message=f"{canonical_key}: value should be an http:// or https:// URL",
                        fix=f"Use '{canonical_key}: https://...'.",
                        snippet=text,
                    )
                )

    # Require at least one valid Signed-off-by: DCO line
    if not sob_identities and not saw_sob_line:
        issues.append(
            Issue(
                severity="ERROR",
                line=trailer_block[-1][0],
                rule="trailer-missing-sob",
                message="Missing valid Signed-off-by: DCO trailer",
                fix="Add 'Signed-off-by: Full Name <email@domain>' (e.g., via 'git commit -s').",
            )
        )

    # Every Co-developed-by: must have a matching Signed-off-by: for the same author
    for lineno, raw_line, name, email in co_developed:
        norm = normalize_identity(name, email)
        if norm not in sob_identities:
            if norm[1] in sob_emails:
                detail = (
                    f"Co-developed-by: name '{norm[0]}' does not match "
                    f"Signed-off-by: name '{sob_emails[norm[1]]}' for <{email}>"
                )
            else:
                detail = f"Co-developed-by: author '{name} <{email}>' is missing a matching Signed-off-by:"
            issues.append(
                Issue(
                    severity="ERROR",
                    line=lineno,
                    rule="trailer-codeveloped-sob",
                    message=detail,
                    fix=f"Add matching 'Signed-off-by: {name} <{email}>' in the trailer block.",
                    snippet=raw_line,
                )
            )

    return ValidationResult(source=source, skipped=False, skip_reason="", issues=tuple(issues))


def format_result(result: ValidationResult, strict: bool = False) -> str:
    """Format validation diagnostics for human-readable terminal output."""
    if result.skipped:
        return f"{result.source}: SKIPPED ({result.skip_reason})"

    lines: list[str] = []
    for issue in result.issues:
        sev = "ERROR" if (issue.severity == "ERROR" or strict) else "WARNING"
        lines.append(f"{result.source}:{issue.line}: {sev} [{issue.rule}]: {issue.message}")
        if issue.snippet:
            lines.append(f"  > {issue.snippet}")
        lines.append(f"  Fix: {issue.fix}")
    return "\n".join(lines)


def run_git(args: list[str], repo: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def validate_git_range(rev_range: str, repo: Path, strict: bool) -> int:
    rev_list = run_git(["rev-list", "--reverse", rev_range], repo)
    if rev_list.returncode != 0:
        err = rev_list.stderr.strip() or f"invalid git revision range '{rev_range}'"
        print(f"ERROR: git rev-list failed: {err}", file=sys.stderr)
        return 2

    shas = [line.strip() for line in rev_list.stdout.splitlines() if line.strip()]
    if not shas:
        print(f"OK: no commits in range '{rev_range}'.")
        return 0

    total_errors = 0
    total_warnings = 0
    skipped_count = 0
    failed_commits = 0

    for sha in shas:
        msg_proc = run_git(["log", "-1", "--format=%B", sha], repo)
        if msg_proc.returncode != 0:
            err = msg_proc.stderr.strip() or f"failed to read commit {sha}"
            print(f"ERROR: git log failed for {sha}: {err}", file=sys.stderr)
            return 2

        short_sha = sha[:12]
        result = validate_message(msg_proc.stdout, source=f"commit {short_sha}", strict=strict)
        if result.skipped:
            skipped_count += 1
            print(format_result(result, strict=strict))
            continue

        total_errors += len(result.errors)
        total_warnings += len(result.warnings)
        if result.issues:
            out_stream = sys.stderr if result.failed(strict=strict) else sys.stdout
            print(format_result(result, strict=strict), file=out_stream)
        if result.failed(strict=strict):
            failed_commits += 1

    checked = len(shas) - skipped_count
    if failed_commits:
        print(
            f"FAIL: {failed_commits}/{len(shas)} commit(s) failed "
            f"({total_errors} error(s), {total_warnings} warning(s), {skipped_count} skipped).",
            file=sys.stderr,
        )
        return 1

    print(
        f"OK: {checked}/{len(shas)} commit(s) validated "
        f"(0 errors, {total_warnings} warning(s), {skipped_count} skipped)."
    )
    return 0


def validate_file(path: Path, strict: bool) -> int:
    if not path.is_file():
        print(f"ERROR: commit message file not found: {path}", file=sys.stderr)
        return 2

    try:
        raw_message = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        print(f"ERROR: failed to read {path}: {exc}", file=sys.stderr)
        return 2

    result = validate_message(raw_message, source=str(path), strict=strict)
    if result.skipped:
        return 0

    if result.issues:
        out_stream = sys.stderr if result.failed(strict=strict) else sys.stdout
        print(format_result(result, strict=strict), file=out_stream)

    if result.failed(strict=strict):
        print(
            f"FAIL: {path} failed Linux kernel commit message validation "
            f"({len(result.errors)} error(s), {len(result.warnings)} warning(s)).",
            file=sys.stderr,
        )
        return 1

    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate Git commit messages against Linux kernel commit rules."
    )
    parser.add_argument(
        "commit_msg_file",
        nargs="?",
        help="Path to commit message file (default mode for git commit-msg hook)",
    )
    parser.add_argument(
        "--git",
        dest="rev_range",
        metavar="REV_RANGE",
        help="Validate all commits in a Git revision range (e.g., HEAD~5..HEAD)",
    )
    parser.add_argument(
        "--repo",
        default=".",
        help="Path to Git repository when using --git (default: current directory)",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Treat warnings as errors and validate auto-generated Merge/Revert/fixup!/squash! commits",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if bool(args.commit_msg_file) == bool(args.rev_range):
        parser.error("provide either <commit_msg_file> or --git <REV_RANGE> (not both)")

    if args.rev_range:
        return validate_git_range(args.rev_range, Path(args.repo), strict=args.strict)

    return validate_file(Path(args.commit_msg_file), strict=args.strict)


if __name__ == "__main__":
    raise SystemExit(main())
