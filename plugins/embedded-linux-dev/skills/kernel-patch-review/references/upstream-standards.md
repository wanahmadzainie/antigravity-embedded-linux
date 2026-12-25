# Upstream Linux Kernel Review Checklist

## Common Patch Blockers
- [ ] Mixing unrelated cleanups/reformatting with functional bug fixes
- [ ] Leaving temporary debug `pr_info` / `dev_info` noise in hot paths
- [ ] Breaking `git bisect` (e.g., driver relies on DT header added in a later
      commit, or symbol renamed without updating all callers in the same commit)
- [ ] Missing `dev_err_probe()` causing `-EPROBE_DEFER` error spam on boot
- [ ] Missing `of_node_put()` / `put_device()` / `clk_disable_unprepare()` on
      error paths when not using `devm_*`
- [ ] Adding `#ifdef` board hacks in generic drivers instead of `of_device_id`
      match data or DT properties
- [ ] `checkpatch.pl --strict` warnings left unresolved without justification
- [ ] Missing human-certified `Signed-off-by:` DCO before submission (or
      AI-added `Signed-off-by:`, which violates `coding-assistants.rst`),
      missing `--base=<commit>`, missing `v2` changelog, or dropping reviewer
      `Reviewed-by:`/`Tested-by:` tags on unchanged patches during respins
- [ ] Unverified AI-found bug report lacking a reproducer, missing fix or
      `Fixes:` tag, or failing to explicitly disclose what could not be built,
      tested, or reproduced (`Documentation/process/coding-assistants.rst`)
- [ ] Meaningful tool/AI-generated code, fix, or changelog lacking transparent
      disclosure (tool, affected scope, prompt/input summary, testing) in the
      cover letter or changelog (`Documentation/process/generated-content.rst`)

## Upstream Process References
- `Documentation/process/submitting-patches.rst`
- `Documentation/process/coding-assistants.rst`
- `Documentation/process/generated-content.rst`
- `Documentation/process/security-bugs.rst`

## Helpful Commands
- Enforce commit message rules automatically via Git `commit-msg` hook or validate a commit range:
  `git config core.hooksPath /path/to/antigravity-embedded-linux/hooks`
  `ln -sf /path/to/antigravity-embedded-linux/hooks/commit-msg .git/hooks/commit-msg`
  `/path/to/antigravity-embedded-linux/scripts/check-commit-msg.py --git HEAD~5..HEAD`
- Find subsystem maintainers for a file or formatted patch series:
  `./scripts/get_maintainer.pl -f <touched/file>`
  `git format-patch -o /tmp/patches <base>..HEAD && ./scripts/get_maintainer.pl /tmp/patches/*.patch`
- Inspect commit log style in the touched subsystem:
  `git log --oneline -n 20 -- <touched/path>`
- Check bisectability of a series:
  `git rebase -i --exec "make -j\$(nproc) ARCH=<arch> CROSS_COMPILE=<prefix> <target>" <base>`
- Preview email headers and recipients before sending (`--dry-run`):
  `git send-email --dry-run --to=<maintainer> --cc=<list> /tmp/patches/*.patch`
  *(For single patches without a cover letter, `--to-cmd='./scripts/get_maintainer.pl --noroles --norolestats'` also works directly.)*
