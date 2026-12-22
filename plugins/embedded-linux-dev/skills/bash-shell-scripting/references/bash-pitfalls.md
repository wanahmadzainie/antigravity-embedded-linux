# Common Embedded Bash Pitfalls & Safe Skeleton

## High-Frequency Bugs to Catch in Review
- **`sha256sum * > SHA256SUMS` (and `find . ... > SHA256SUMS`):** On re-run
  when `SHA256SUMS` already exists, `*` expands to include it before `>`
  truncates it to 0 bytes, causing `sha256sum` to hash an empty `SHA256SUMS`
  and fail `sha256sum -c` (with `find .`, `>` creates the file first so even
  the first run hits it). Write to a temp file outside the glob or pass explicit
  file lists.
- **`trap cleanup EXIT SIGINT SIGTERM` vs POSIX `/bin/sh`:** In **Bash**,
  `EXIT` already runs on `SIGINT`/`SIGTERM`, so trapping all three runs
  `cleanup` twice unless guarded (`trap - EXIT`). Conversely, in **POSIX
  `/bin/sh` (`dash` / BusyBox `ash`)**, `EXIT` alone does **not** run on
  signals — trap `EXIT` and `HUP INT TERM` with a single-run guard and re-raise
  the signal.
- **`(( count++ ))` under `set -e`:** When `count=0`, `(( count++ ))` evaluates
  to `0` (exit status `1`) and immediately aborts the script. Use `(( ++count ))`
  or `count=$(( count + 1 ))`.
- **`set -o pipefail` + `SIGPIPE` (`141`):** Piping a large stream into a reader
  that closes early (`head -n 1`, `grep -q`) sends `SIGPIPE` to the upstream
  writer, failing the pipeline under `pipefail`. Limit output upstream or
  capture/handle status explicitly.
- **`if [ "$(id -u)" -ne 0 ]; then exit; fi`:** Bare `exit` returns `0` (false
  success). Always pass an explicit non-zero code (`exit 1`), and prefer
  `$(id -u)` over Bash-only `$EUID` for POSIX portability.
- **Unchecked `find` loops:** Always count matched items if zero matches should
  be an error rather than a silent "completed successfully".
- **`df --local -P` on colon-named mounts (e.g., `ubi0:root`):** GNU `df --local`
  treats device names containing `:` as remote mounts and skips `/`. Use
  `findmnt` or `/proc/mounts` filtering on embedded flash targets.

## Minimal Safe Bash Skeleton
```bash
#!/usr/bin/env bash
set -euo pipefail

SCRIPT_NAME="$(basename -- "$0")"
readonly SCRIPT_NAME
TMP_DIR=""

cleanup() {
    local rc=$?
    if [ -n "${TMP_DIR}" ]; then
        rm -rf -- "${TMP_DIR}" || true
    fi
    exit "${rc}"
}
trap cleanup EXIT

die() {
    printf '%s: ERROR: %s\n' "${SCRIPT_NAME}" "$*" >&2
    exit 1
}

main() {
    TMP_DIR="$(mktemp -d)"
    # ...
}

main "$@"
```
