---
name: kernel-patch-review
description: >-
  Use this skill when reviewing, cleaning up, splitting, preparing, or
  submitting Linux kernel commits and patch series (checkpatch, b4, git
  format-patch, git send-email, DCO/trailers) for upstream or internal review.
---

# Linux Kernel Patch Preparation & Review

Ensure every kernel commit is self-contained, bisectable, cleanly formatted,
and verified against Linux kernel maintainer standards.

## Patch Hygiene & Static Verification
1. **Atomic, Bisectable Commits:**
   - Separate DT binding YAML, `.dts`/`.dtsi`, driver changes, and `defconfig`
     updates into distinct commits that each build cleanly on their own.
2. **Commit Message & DCO Standards:**
   - Subject: `<subsystem>: <concise imperative summary>` (<= 72 chars, no
     trailing period).
   - Body: Explain **why** the change is needed (hardware behavior, bug root
     cause, verification done), wrapped at ~72 characters.
   - Trailers (in chronological order, no blank lines between trailers):
     `Fixes: <12-char-sha> ("<subject>")` (generated via
     `git log -1 --abbrev=12 --format='Fixes: %h ("%s")'`, never line-wrapped),
     `Cc: stable@vger.kernel.org` (when eligible for stable backport),
     `Reported-by:` + `Closes: <url>`, `Suggested-by:`, human-certified
     `Signed-off-by: Real Name <email>` (`git commit -s` DCO — **never** added
     autonomously by an AI agent), and collected `Reviewed-by:` / `Acked-by:` /
     `Tested-by:` tags on respins.
3. **Automated Checks:**
   ```bash
   # Enforce commit message rules locally via git hook or over a commit range
   git config core.hooksPath /path/to/antigravity-embedded-linux/hooks
   # Or symlink/copy: ln -sf /path/to/antigravity-embedded-linux/hooks/commit-msg .git/hooks/commit-msg
   # Standalone pre-merge / CI check across a revision range:
   /path/to/antigravity-embedded-linux/scripts/check-commit-msg.py --git HEAD~5..HEAD

   # Check a commit range directly via git (or use `b4 prep --check` for upstream series)
   ./scripts/checkpatch.pl --strict --codespell --git <base>..HEAD

   # Check touched files with sparse (C=2 checks all files; C=1 only recompiled), W=1, and Coccinelle
   make ARCH=<arch> CROSS_COMPILE=<prefix> W=1 C=2 <target-or-subdir/>
   make ARCH=<arch> coccicheck MODE=report M=<subdir>
   ```
   Verify SPDX license identifiers on all newly added files (`// SPDX-License-Identifier: GPL-2.0-only`
   in `.c`, `/* SPDX-License-Identifier: GPL-2.0-only */` in `.h`,
   `// SPDX-License-Identifier: (GPL-2.0-only OR BSD-2-Clause)` in `.dts`/`.dtsi`,
   and `# SPDX-License-Identifier: (GPL-2.0-only OR BSD-2-Clause)` in YAML).
4. **Upstream Git & Mailing-List Submission Workflow:**
   - Rebase cleanly onto the maintainer's target tree (linear history, zero
     merge commits); prefix target tree when required (e.g., `[PATCH net]` vs.
     `[PATCH net-next]`).
   - Generate patches with `--base=<commit>` (so CI bots know the base tree),
     a cover letter (`--cover-letter`) for multi-patch series, and `-v<N>` with
     a clear changelog (`Changes in v2:` below `---` or in the cover letter,
     with a `Link:` to the prior version). Always send `v2+` as a **fresh
     thread** (do not attach it with `--in-reply-to` to `v1`).
     ```bash
     # Recommended: b4 handles cover letters, auto To/Cc, trailers, and versioning
     b4 prep --auto-to-cc && b4 prep --check && b4 send --dry-run

     # Manual git format-patch / send-email (note: cover letter has no diff,
     # so pass explicit --to/--cc collected across all patch files, including v2+ names)
     git format-patch --cover-letter --base=<base-commit> -v<N> -o /tmp/patches <base>..HEAD
     ./scripts/get_maintainer.pl --noroles --norolestats /tmp/patches/*.patch
     git send-email --dry-run --to=<maintainer> --cc=<list> /tmp/patches/*.patch
     ```
   - Send plain-text patches only (never HTML, base64-mangled, or word-wrapped),
     and reply inline (interleaved, never top-posting) on mailing lists.

## AI Coding Assistants & Tool-Generated Content
Follow `Documentation/process/coding-assistants.rst` and
`Documentation/process/generated-content.rst` on all kernel work:
1. **DCO & Licensing Guardrail:**
   - All contributions must comply with `GPL-2.0-only` and carry valid SPDX
     headers.
   - **AI agents MUST NOT add `Signed-off-by:` tags.** Only the human
     submitter can legally certify the DCO after reviewing all code, verifying
     licensing, and taking full responsibility for the contribution.
   - **Never send patches or emails autonomously** — prepare commits,
     maintainer lists, and `--dry-run` commands for human review and sending.
2. **AI-Assisted Bug Finding & Fixing Procedure:**
   - Read the full relevant kernel process docs first (not isolated keyword
     snippets) and record the base commit ID.
   - For non-trivial bugs, attempt a reproducer before reporting; stop and
     drop the finding if it cannot be verified as real.
   - Write and verify a fix in the same session (zero new build warnings,
     passes `checkpatch.pl`, detailed commit message with `Fixes:` tag, and
     **no** `Signed-off-by:` tag).
   - Identify recipients with `scripts/get_maintainer.pl`, check the kernel
     threat model to separate regular bugs (`submitting-patches.rst`) from
     vulnerabilities (`security-bugs.rst`), and **explicitly state anything
     that could not be built, tested, or reproduced**.
3. **Tool-Generated Content Transparency:**
   - When meaningful code, fixes, bug-detection findings, or changelogs are
     generated by a tool/AI (beyond trivial spelling, formatting, or
     mechanical refactors), disclose in the changelog or cover letter (per
     `Documentation/process/generated-content.rst`; do not add obsolete
     `Assisted-by:` trailers): tools used, affected scope, prompt/input
     summary, and how the change was tested.

## Multi-Angle Parallel Review Pattern (for Patch Series)
For series with multiple commits or critical drivers, fan out read-only review
angles (via parallel subagents or `run_workflow`) and aggregate findings:
1. **Subsystem, Concurrency & Security Reviewer:** Error paths, locking and
   concurrency, DMA, unbind races, untrusted input bounds/overflows, and
   kernel info-leak prevention (zeroed padding, `%pK` vs. raw pointers).
2. **DT & Defconfig Reviewer:** Binding schema compliance, polarity/units,
   `savedefconfig` minimality.
3. **Hardware / Schematics Parity Reviewer:** Pin numbers, clock rates,
   register offsets, and silicon errata against datasheets.
4. **Style & Upstream Standards Reviewer:** `checkpatch.pl --strict`, SPDX,
   Y2038 safety, commit log clarity, and bisectability.

See [references/upstream-standards.md](./references/upstream-standards.md) for
common review blockers.
