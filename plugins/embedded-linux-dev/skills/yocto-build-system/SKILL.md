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

## 1. Environment Provisioning & Layer Architecture
1. **Reproducible Layer Management:**
   - Provision multi-layer workspaces declaratively using `bitbake-setup`
     (modern OpenEmbedded/BitBake standard), `kas`, or pinned manifests — avoid
     undocumented manual `git clone` steps.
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

## 2. Build Performance & Reproducibility
1. **Shared Caches & Hash Equivalence:**
   - Persist `DL_DIR` and `SSTATE_DIR` outside disposable `build/` trees; in CI
     and teams, configure `SSTATE_MIRRORS` paired with a shared Hash Equivalence
     server (`BB_SIGNATURE_HANDLER = "OEEquivHash"`, `BB_HASHSERVE`,
     `BB_HASHSERVE_UPSTREAM`) so harmless rebuilds reuse sstate artifacts.
   - Use `PRSERV_HOST` when publishing package feeds requiring monotonic PR
     increments.
2. **Heterogeneous SoCs & SDKs:**
   - Use `BBMULTICONFIG` (`conf/multiconfig/*.conf`) for heterogeneous multi-core
     SoCs (e.g., Linux application cores + MCU/RTOS firmware builds).
   - Generate relocatable cross-development toolchains via
     `bitbake -c populate_sdk <image>` (standard SDK) or
     `bitbake -c populate_sdk_ext <image>` (extensible eSDK).

## 3. Scaffolding & Automated Testing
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

See [references/build-system-checklist.md](./references/build-system-checklist.md)
for CI caching, reproducibility, and layer hygiene checks.
