---
name: yocto-build-system
description: >-
  Use this skill when setting up, configuring, or optimizing a Yocto Project /
  OpenEmbedded build system, managing layers (bitbake-setup, kas, bblayers),
  configuring sstate/hash equivalence, multiconfig, SDK/eSDK generation,
  recipetool scaffolding, or automated runqemu/testimage/oe-selftest checks.
---

# Yocto Project Build System & Layer Architecture

Design reproducible, fast, CI-ready Yocto Project / OpenEmbedded build setups
that scale cleanly across current LTS and latest Yocto releases.

## 1. Workspace Onboarding, Release Detection & Source Priority
1. **Identify the Target Release Before Editing:**
   - Inspect `bitbake --version`, `conf/layer.conf` (`LAYERSERIES_COMPAT_<layer>`,
     `BBFILE_COLLECTIONS`), `kas*.yml`, `bitbake-setup` configs, `bblayers.conf`,
     and release branch tags before giving version-sensitive guidance.
   - Note that modern Yocto Project development uses `bitbake-setup` and
     individual `bitbake`, `openembedded-core`, `meta-yocto`, and `yocto-docs`
     repositories rather than legacy `poky` `master` workflows; match whatever
     the target workspace uses.
2. **Official-Doc-First Source Priority:**
   - Prefer (1) checked-out workspace metadata, (2) `https://docs.yoctoproject.org/`
     (matched to the workspace release), (3) `https://docs.yoctoproject.org/bitbake/`,
     (4) official Git (`git.yoctoproject.org`, `git.openembedded.org`) over
     GitHub mirrors, and (5) `https://layers.openembedded.org/`.
   - Verify online when asked for current LTS windows, latest releases,
     migration rules, or active security/CVE status.

## 2. Environment Provisioning & Layer Architecture
1. **Reproducible Layer Management:**
   - Provision multi-layer workspaces declaratively using `bitbake-setup`
     (modern OpenEmbedded/BitBake standard), `kas`, or pinned manifests — avoid
     undocumented manual `git clone` steps.
   - In `kas`, keep layer repos and commit/lockfile refs explicit, factor shared
     repo/layer definitions into small reusable include files, avoid hardcoded
     host paths, and separate local developer overrides from committed CI files
     (`kas checkout` / `kas shell` / `kas build`).
   - Maintain strict layer separation:
     - **BSP layer (`meta-<bsp>`):** machine configs, kernel, bootloader,
       firmware, hardware-specific recipes only.
     - **Distro layer (`meta-<distro>`):** distro policy (`DISTRO_FEATURES`,
       init manager, security flags, toolchain/libc choice).
     - **Software / Application layer (`meta-<app>`):** userspace applications
       and custom services independent of board hardware.
2. **Configuration Hygiene (`local.conf` / `site.conf` / `bblayers.conf`):**
   - Keep machine-independent policy in a custom `conf/distro/<distro>.conf`,
     not accumulated inside `build/conf/local.conf` (restrict `local.conf` to
     host-local parallelism, cache paths, and `MACHINE`/`DISTRO` selection).
   - Keep `bblayers.conf` generated from your declarative `bitbake-setup` /
     `kas` configuration rather than hand-maintained per developer.

## 3. Build Performance, CI Caching & Reproducibility
1. **Shared Caches & Hash Equivalence:**
   - Persist `DL_DIR` and `SSTATE_DIR` separately outside disposable `build/`
     trees (never persist `TMPDIR`/`tmp/` as a portable CI cache). Key CI
     caches by Yocto release, layer lockfile/refs, `DISTRO`, `MACHINE`/tune,
     libc/compiler settings, and build container image; keep secrets and mirror
     tokens out of caches and CI logs.
   - In CI and teams, configure `SSTATE_MIRRORS` paired with a shared Hash
     Equivalence server (`BB_SIGNATURE_HANDLER = "OEEquivHash"`,
     `BB_HASHSERVE`, `BB_HASHSERVE_UPSTREAM`) so harmless rebuilds reuse sstate
     artifacts.
   - Use `PRSERV_HOST` when publishing package feeds requiring monotonic PR
     increments.
2. **Heterogeneous SoCs & SDKs:**
   - Use `BBMULTICONFIG` (`conf/multiconfig/*.conf`) for heterogeneous multi-core
     SoCs (e.g., Linux application cores + MCU/RTOS firmware builds).
   - Generate relocatable cross-development toolchains via
     `bitbake -c populate_sdk <image>` (standard SDK) or
     `bitbake -c populate_sdk_ext <image>` (extensible eSDK).

## 4. Scaffolding & Automated Testing
```bash
# Scaffold a new recipe from an upstream URL or local source tree
recipetool create -o <path/to/recipe.bb> <source-url-or-dir>

# Boot and validate an image under QEMU (add `slirp` in rootless/containerized CI without TAP)
runqemu <machine> <image> nographic slirp

# Run automated target runtime tests (requires IMAGE_CLASSES += "testimage")
bitbake -c testimage <image>

# Run Yocto package runtime tests (ptest) in test/CI images (DISTRO_FEATURES += "ptest")
# Add EXTRA_IMAGE_FEATURES += "ptest-pkgs" ONLY to test images, never production images
ptest-runner

# Run OpenEmbedded / layer self-tests & reproducibility checks (requires `meta-selftest` in an isolated build dir)
oe-selftest -r <test_module>
oe-selftest -r reproducible.ReproducibleTests.test_reproducible_builds
```

For recipe authoring/auditing and BitBake metadata rules, use
`yocto-recipe-metadata`; for build/QA/sstate failures, use `yocto-build-debug`.

See [references/build-system-checklist.md](./references/build-system-checklist.md)
for CI caching, reproducibility, and layer hygiene checks, and
[references/official-sources.md](./references/official-sources.md) for primary
Yocto/BitBake documentation links and workspace discovery patterns.
