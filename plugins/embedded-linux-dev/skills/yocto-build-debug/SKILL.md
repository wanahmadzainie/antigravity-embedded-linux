---
name: yocto-build-debug
description: >-
  Use this skill when diagnosing and fixing Yocto Project / BitBake build
  failures, parse errors, layer dependency errors, missing providers, fetch,
  patch, configure, compile, install, package, or QA errors, unexpected sstate
  rebuilds, task signature diffs, or slow/disk-bound Yocto builds.
---

# Yocto Build, QA & Sstate Debugging

Diagnose BitBake failures systematically from build logs and metadata
introspection before modifying recipes or invalidating caches.

## 1. Establish Build Context First
1. **Identify the Build Entrypoint:**
   - Check for `kas*.yml`, `bitbake-setup`, `oe-init-build-env`, container
     wrappers, `Makefile`, or CI scripts; run commands through the project's
     active build environment.
2. **Confirm Effective Build Parameters:**
   - Verify `MACHINE`, `DISTRO`, `BBLAYERS`, `DL_DIR`, `SSTATE_DIR`, and the
     **actual `TMPDIR`** (never assume `tmp/` — many builds use `tmp-glibc`,
     `tmp-musl`, multiconfig paths, or a custom `TMPDIR`).
   - Confirm `BBFILE_COLLECTIONS` names whenever layer dependency errors occur
     (`LAYERDEPENDS` uses collection names, not layer directory names).

## 2. Introspection-First Triage Workflow
1. **Reproduce the Narrowest Failing Target:**
   - Prefer a single recipe or task (`bitbake -c <task> <recipe>`) or metadata
     parse (`bitbake -p`) over a full image rebuild.
2. **Scan Logs Before Editing Metadata:**
   - Run [scripts/yocto_log_triage.py](./scripts/yocto_log_triage.py) against
     the build directory to surface recent high-signal failure lines from
     `log.do_*` and `bitbake-cookerdaemon.log`.
   - Inspect the exact failing `temp/log.do_<task>` and `temp/run.do_<task>`
     under `${WORKDIR}` (`bitbake-getvar -r <recipe> WORKDIR`).
3. **Classify the Failure Stage:**
   - **Parse / Layer:** syntax, legacy vs modern `:` override mismatch, missing
     include/class, `LAYERSERIES_COMPAT`, or `LAYERDEPENDS` collection name.
   - **Missing Provider:** distinguish build-time (`PROVIDES` / `DEPENDS`) from
     runtime (`RPROVIDES` / `RDEPENDS` / `IMAGE_INSTALL`).
   - **Fetch:** `SRC_URI`, `SRCREV`, renamed branch, `sha256sum`, `BB_NO_NETWORK`,
     `BB_FETCH_PREMIRRORONLY`, `PREMIRRORS`, or proxy/auth.
   - **Patch:** wrong `S` (`UNPACKDIR` vs `WORKDIR`), patch strip level, order,
     or already-upstreamed hunk.
   - **Configure / Compile / Install:** mismatched build class, missing
     `DEPENDS` / `*-native`, or cross-compile host contamination (never link
     host `/usr/include` or `/usr/lib`).
   - **Package / QA:** `installed-vs-shipped` (`${D}` vs `FILES:*`), `file-rdeps`,
     `already-stripped`, `ldflags`, `32bit-time`, or `patch-status`. Fix the root
     cause rather than adding `INSANE_SKIP`.
   - **Signature / Sstate Rebuild:** inspect task hashes before cleaning caches.

## 3. Core Debugging Commands
```bash
# Quick automated scan of recent failure logs in a build tree
python3 -B <skill-dir>/scripts/yocto_log_triage.py <build-dir>

# Verify layers, providers, appends, and evaluated variables
bitbake-layers show-layers
bitbake-layers show-recipes <recipe>
bitbake-layers show-appends
bitbake-getvar -r <recipe> WORKDIR
bitbake-getvar -r <recipe> SRC_URI
bitbake -e <recipe> | grep -E '^((TMPDIR|WORKDIR|S|B|D|OVERRIDES|DEPENDS)=|(RDEPENDS|FILES):)'

# Inspect task dependency graph and unexpected sstate/signature changes
bitbake -g <target>
bitbake -S printdiff <target>
bitbake-dumpsig <sigdata-or-siginfo>
bitbake-diffsigs <sigdata-a> <sigdata-b>

# Re-run a single task or clean one recipe (avoid nuking all of tmp/ or sstate-cache/)
bitbake -f -c <task> <recipe>
bitbake -c cleansstate <recipe>
```

## 4. Guardrails
- **Never** delete `tmp/` or `sstate-cache/` as a first debugging step; inspect
  logs and task signatures first.
- **Never** run two BitBake invocations against the same `build/` directory
  concurrently.
- **Never** mask QA or license errors with `INSANE_SKIP` or `BBMASK` without
  identifying the root cause and documenting any unavoidable exception.
- **Never** change global `PREFERRED_PROVIDER` or `PREFERRED_VERSION` without
  checking blast radius across recipes and machines.

For recipe syntax/maintenance edits, use `yocto-recipe-metadata`; for image
contents and footprint diffs, use `yocto-rootfs-dev`; for boot/flashing
failures, use `embedded-deploy-release` or `board-bringup`.

See [references/failure-playbook.md](./references/failure-playbook.md) for
stage-by-stage remediation steps and
[references/sstate-cache-debug.md](./references/sstate-cache-debug.md) for
signature analysis, cache hygiene, and build performance tuning.
