---
name: bash-shell-scripting
description: >-
  Use this skill when writing, reviewing, debugging, or hardening Bash or POSIX
  shell scripts for embedded Linux targets, hardware validation tools, or
  build/deployment automation.
---

# Hardened Bash & Embedded Shell Scripting

Write shell scripts that fail cleanly, handle edge cases safely, and work
reliably on both build hosts (GNU Bash) and constrained embedded targets.

## Core Standards
1. **Shebang & Strict Mode:**
   - For Bash scripts: `#!/usr/bin/env bash` (or `#!/bin/bash` if `/usr/bin/env`
     is absent on minimal targets) with `set -euo pipefail`.
   - For BusyBox `ash` / POSIX `/bin/sh` targets: use `#!/bin/sh` with
     `set -eu`, avoid Bash-only features (arrays, `[[ ]]`, `pipefail`, process
     substitution `< <(...)`, `local` (`SC3043`), `read -d ''` (`SC3045`),
     `$EUID`), and verify against `sh -n` and `shellcheck -s sh`.
2. **Safe Cleanup, Temp Files & Security Hygiene:**
   - Create temp files/dirs with `mktemp` / `mktemp -d` (using `umask 077` for
     sensitive data). In **Bash**, a single `trap cleanup EXIT` also runs on
     `SIGINT`/`SIGTERM`; in **POSIX `/bin/sh` (`dash` / BusyBox `ash`)**,
     `EXIT` does **not** fire on signals — trap `EXIT` plus `HUP INT TERM`
     with a single-run guard and re-raise the signal (`trap - "$sig"; kill -"$sig" $$`).
   - Write output files atomically (`tmp` in same directory -> `fsync`/`sync`
     for persistent flash data -> `mv -f`).
   - Never use `eval` on untrusted input, never pass secrets/passwords on
     command-line arguments (visible in `ps`), and validate paths/variables
     before destructive operations (`rm -rf`).
3. **Quoting, Arrays & Loops:**
   - Quote every variable expansion (`"${var}"`).
   - Store dynamic command flags in Bash arrays (`RSYNC_FLAGS=(-avhL)`), never
     in unquoted strings.
   - Iterate paths safely with `find ... -print0` + `while IFS= read -r -d '' f`
     in Bash, or `find ... -exec ... {} +` in POSIX `/bin/sh`.
   - Avoid pipe-to-`while` subshells when mutating counters/state; use process
     substitution `< <(...)` in Bash.
4. **CLI & Logging Hygiene:**
   - Support `-h`/`--help` (exit `0`), `-V`/`--version`, and optional `-v`/`--verbose`.
   - Send errors and diagnostics to `stderr` (`>&2`), keeping `stdout` clean for
     data/piping.
   - Check required commands (`command -v`) and privileges (`id -u`) up front
     and exit non-zero (`exit 1`) on failure.
5. **Embedded Target Quirks:**
   - Treat `/proc/device-tree/*` as NUL-delimited (`grep -aq` or `tr '\0' '\n'`).
   - Account for `noexec` `/tmp` mounts and minimal BusyBox flags (`df`, `lsof`,
     `lsusb`, `stat`, `date`).

## Verification & Formatting
```bash
# Syntax check
bash -n script.sh

# Static analysis (strict)
shellcheck -x script.sh

# Consistent formatting (4-space indent, UPPER_CASE globals/readonly, lower_case locals)
shfmt -i 4 -ci -d script.sh
```

See [references/bash-pitfalls.md](./references/bash-pitfalls.md) for common
embedded shell bugs and a minimal safe script skeleton.
