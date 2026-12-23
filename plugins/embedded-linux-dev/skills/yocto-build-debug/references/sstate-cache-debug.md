# Sstate, Signature & Build Performance Debugging

## 1. Diagnosing Unexpected Rebuilds (Task Signatures)
Prefer signature introspection over wiping `tmp/` or running broad `cleansstate`:

```bash
# Show why a target's task hashes differ from available sstate
bitbake -S printdiff <target>

# Inspect a single task signature file (.sigdata or .siginfo)
bitbake-dumpsig <path/to/sigdata>

# Diff two task signatures to find the exact variable or dependency change
bitbake-diffsigs <sigdata-old> <sigdata-new>

# Compare latest two sigdata files for a recipe task automatically
bitbake-diffsigs -t <recipe> <task>
```

Common causes of unexpected sstate invalidation:
- Unpinned `${AUTOREV}`, timestamps, or host environment leaks (`BB_ENV_PASSTHROUGH_ADDITIONS`)
  entering task variables.
- Machine-specific variables (`MACHINE`, `TUNE_PKGARCH`) leaking into
  architecture-generic recipes (making `allarch` or `PACKAGE_ARCH` recipes
  machine-dependent).
- Missing or misconfigured Hash Equivalence (`BB_SIGNATURE_HANDLER = "OEEquivHash"`,
  `BB_HASHSERVE`) causing downstream rebuilds after harmless upstream edits.
- Only add `vardepsexclude` / `BB_BASEHASH_IGNORE_VARS` when justified by
  official BitBake docs and verified not to hide real build dependencies.

## 2. Sstate & Download Cache Hygiene
- Keep `DL_DIR` and `SSTATE_DIR` outside disposable `build/` trees.
- Share `SSTATE_DIR` across compatible builds; key CI caches by Yocto release,
  layer lockfile/refs, `DISTRO`, `MACHINE`/tune, libc/compiler settings, and
  build container image.
- Never persist `TMPDIR` (`tmp/`) as a portable cache across runners or major
  metadata transitions.
- When cleaning a single broken recipe, prefer `bitbake -c cleansstate <recipe>`
  (or `cleanall` only if a cached download tarball itself is corrupt).

## 3. Host Performance & Disk Pressure
- Record host CPU cores, RAM, swap, free disk space, **free inodes** (`df -ih`),
  filesystem type, and container/VM limits before tuning parallelism.
- Inspect `BB_NUMBER_THREADS`, `PARALLEL_MAKE`, and `BB_PRESSURE_MAX_CPU` /
  `BB_PRESSURE_MAX_MEMORY` / `BB_PRESSURE_MAX_IO` (prevent OOM kills on large
  C++/Rust/LLVM builds without sacrificing throughput on smaller recipes).
- Enable `INHERIT += "rm_work"` on disk-constrained CI runners and exclude
  recipes under active debugging via `RM_WORK_EXCLUDE += "<recipe>"`.
- Avoid running `TMPDIR` on slow network filesystems (NFS/SMB) or Windows-mounted
  DrvFS paths under WSL; use local Linux-native filesystems (`ext4`/`xfs`/`btrfs`).
