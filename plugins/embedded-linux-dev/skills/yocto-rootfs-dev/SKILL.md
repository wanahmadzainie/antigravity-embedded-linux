---
name: yocto-rootfs-dev
description: >-
  Use this skill when building, analyzing, or optimizing a Yocto Project base OS
  and root filesystem, explaining why a package is in an image, estimating image
  size or what-if package removals, customizing systemd/Busybox, iterating on
  recipes with devtool, or generating SPDX SBOM, license manifests, and CVE
  reports.
---

# Yocto Base OS, Rootfs & `devtool` Workflow

Build minimal, reproducible, hardened root filesystems and iterate rapidly
without breaking dependency boundaries.

## Root Filesystem Engineering
1. **Minimal Image Composition:**
   - Start from `core-image-minimal` (or a clean custom `inherit core-image`)
     and organize additions into logical `packagegroup-*.bb` recipes.
   - Prune unneeded features via `PACKAGECONFIG:remove` and
     `BAD_RECOMMENDATIONS` (e.g., `udev-hwdb` when USB/PCI ID strings are
     unneeded), verifying runtime tools and scripts still work.
2. **Busybox vs. Full GNU Utilities:**
   - Avoid shipping duplicate Busybox applets alongside full GNU packages
     (`findutils`, `grep`, `procps`, `rsyslog`) via Busybox `.cfg` fragments.
   - Keep full GNU packages where runtime scripts or apps depend on specific
     output formats or flags (`procps`, `bash`, `util-linux`, `tar`).
3. **Init, Target Config Drop-Ins & Least Privilege (`systemd`):**
   - Configure `systemd` (`logind`, `journald`, service overrides) and OS
     subsystems using declarative drop-ins (`/etc/systemd/*.conf.d/`,
     `/etc/systemd/system/<unit>.d/`, `/etc/sysctl.d/`, `/etc/tmpfiles.d/`,
     `/etc/udev/rules.d/`) rather than overwriting upstream config files.
   - Create dedicated non-root service accounts via `inherit useradd`
     (`USERADD_PACKAGES`, `USERADD_PARAM:${PN}`) instead of running custom
     daemons as `root`; enable `USERADDEXTENSION = "useradd-staticids"`
     (`USERADD_UID_TABLES`/`USERADD_GID_TABLES`) so UIDs/GIDs stay deterministic
     across A/B OTA updates and reproducible builds.
   - Remove `debug-tweaks`, `allow-empty-password`, `empty-root-password`, and
     `allow-root-login` from production `IMAGE_FEATURES`; enable
     `require conf/distro/include/security_flags.inc` and `read-only-rootfs`
     where hardware/use-case allows.
4. **SBOM, CVE & Hardening:**
   - Enable `INHERIT += "create-spdx"` (default in Poky; generates SPDX 3.0
     JSON-LD via `create-spdx-3.0` on Styhead 5.1+ or SPDX 2.2 on Scarthgap 5.0
     LTS) paired with `INHERIT += "cve-check"` on Scarthgap 5.0–Whinlatter 5.3
     (preserve `downloads/` so cached NVD2 databases are reused), offline
     `INHERIT += "vex"` on Styhead 5.1+ (mutually exclusive with `cve-check`),
     or `sbom-cve-check` (`OE_FRAGMENTS += "core/yocto/sbom-cve-check"`,
     replacing removed `cve-check` on Wrynose 6.0 LTS / `master`).
   - Record justified CVE dispositions as
     `CVE_STATUS[CVE-YYYY-NNNNN] = "<detail>: <reason>"` using valid
     `CVE_CHECK_STATUSMAP` keys (`not-applicable-config`,
     `not-applicable-platform`, `cpe-incorrect`, `fixed-version`, `disputed`,
     `upstream-wontfix`, `backported-patch`) — never deprecated
     `CVE_CHECK_IGNORE`. Audit license manifests (`INCOMPATIBLE_LICENSE`) and
     keep generated SBOMs tied to exact build config and source refs (for deep
     CVE reachability, CPE mapping, and compliance triage, use
     `embedded-linux-security`).

## Image Analysis ("Why Is It Included?" & "What-If" Removal)
- Never assume a package is directly listed in `IMAGE_INSTALL` — trace
  packagegroups, `IMAGE_FEATURES`, `RDEPENDS`, `RRECOMMENDS`, and automatic
  `shlibs` dependencies before proposing removal.
- Scan manifests, `pkgdata`, `buildhistory`, `.dot` graphs, and layer metadata
  quickly with [scripts/find_image_package_refs.py](./scripts/find_image_package_refs.py)
  (`python3 -B <skill-dir>/scripts/find_image_package_refs.py <build-dir> <package>`).
- Before pruning a package ("what-if" change), verify runtime services, scripts,
  kernel modules, firmware, OTA/recovery paths, and whether the cleanest lever
  is image/packagegroup removal, `PACKAGECONFIG:remove`, `BAD_RECOMMENDATIONS`,
  or subpackage splitting.

## Fast Kernel/Driver/App Iteration with `devtool`
```bash
# Check out recipe source into workspace/sources/<recipe>
devtool modify <recipe>

# Edit code, rebuild, and push to a writable dev target over SSH (fails on read-only-rootfs)
devtool build <recipe>
devtool deploy-target <recipe> root@<target-ip>
# Clean up deployed files on target when finished: devtool undeploy-target <recipe> root@<target-ip>

# Export clean patches back into your meta layer and clean workspace
devtool finish <recipe> <path/to/meta-layer>
```

## Verification Steps
- Inspect final installed packages and sizes in `build/tmp*/deploy/images/<machine>/*.manifest`
  and `buildhistory` (`INHERIT += "buildhistory"`).
- Check variable resolution with `bitbake-getvar -r <recipe> <VAR>` (or
  `bitbake -e <recipe>`), package ownership with
  `oe-pkgdata-util lookup-recipe <pkg>`, and file ownership with
  `oe-pkgdata-util find-path <target-path>`.
- For custom recipes, `inherit ptest` with a `run-ptest` script and execute
  `ptest-runner` on dedicated test images (`ptest-pkgs` excluded from release
  images).

For recipe creation/updates/audits, use `yocto-recipe-metadata`; for build/QA
failures, use `yocto-build-debug`.

See [references/yocto-debug-commands.md](./references/yocto-debug-commands.md)
for common BitBake and rootfs inspection commands, and
[references/image-analysis-playbook.md](./references/image-analysis-playbook.md)
for "why is this package in my image?" and "what-if" removal workflows.
