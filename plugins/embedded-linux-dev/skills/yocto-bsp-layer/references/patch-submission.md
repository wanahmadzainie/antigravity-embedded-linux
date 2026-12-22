# Yocto Project / OpenEmbedded Git & Patch Submission Guide

## 1. Git Commit Message Format
- **Subject:** `<recipe-or-component>: <short imperative summary>` (<= 72
  chars, no trailing period; e.g., `systemd: add drop-in for journald`).
- **Body:** Explain **why** the change is required (root cause, upstream
  context, build/runtime test done), wrapped at ~72 characters.
- **Required & Standard Trailers:**
  - `Signed-off-by: Real Name <email>` (`git commit -s` — mandatory DCO,
    **certified by the human submitter**; AI agents must NOT auto-add
    `Signed-off-by:` or send emails autonomously)
  - `CVE: CVE-YYYY-NNNNN` (when fixing a tracked CVE)
  - `[YOCTO #<bug-id>]` (when referencing a Yocto Project Bugzilla entry)

## 2. Recipe `.patch` File Headers (`patch-status` QA)
Every `.patch` file carried inside a recipe's `files/` directory must include
both human-certified `Signed-off-by:` and a valid `Upstream-Status:` header:
- `Pending` — Not yet submitted upstream
- `Submitted [where]` — Submitted upstream (include mailing list / PR / bug URL)
- `Backport [ref]` — Backported from a newer upstream commit/version or already
  merged upstream for a future release (replaces deprecated `Accepted`)
- `Denied` — Rejected upstream (explain reason in patch description)
- `Inactive-Upstream [lastcommit: <date> / lastrelease: <date>]` — Upstream dead
- `Inappropriate [reason]` — Not suitable upstream (e.g., `[embedded specific]`,
  `[configuration]`, `[oe specific]`)

For CVE patches, also include `CVE: CVE-YYYY-NNNNN` in the patch header (and
name the file `CVE-YYYY-NNNNN.patch` when applicable) so `cve-check`/VEX/SPDX
tooling detects it.

## 3. Mailing-List Submission & Branch Policy
- **Target `master` first:** Submit fixes to `master` before requesting
  stable-branch backports; keep history linear (rebase cleanly, no merge
  commits).
- **Validate before sending:** Run `scripts/patchtest` (with `meta-selftest`
  and `meta/lib/patchtest/requirements.txt`), `oelint-adv`, and
  `yocto-check-layer`.
- **Format & Send (plain text via `git send-email`):**
  ```bash
  # Example: multi-patch v2 series targeting master (omit <branch> for master;
  # use "<layer>][<branch>][PATCH" only for stable-branch backports)
  git format-patch --cover-letter \
    --subject-prefix="<layer>][PATCH" -v2 \
    -o /tmp/yocto-patches <base>..HEAD

  git send-email --dry-run --to <layer-mailing-list> /tmp/yocto-patches/*.patch
  ```
- Include a concise `Changes in v2:` summary on respins (in the cover letter
  for series, or below `---` for single patches).
