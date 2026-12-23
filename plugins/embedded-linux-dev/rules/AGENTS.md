# Embedded Linux Engineering Rules (Global)

Always apply these baseline standards when working across the embedded Linux
lifecycle — board bring-up, bootloaders, Linux kernel, device drivers, Device
Tree, Yocto Project build system/BSP/rootfs, security hardening, OTA updates,
target validation, shell scripting, and Linux userspace C/C++ applications
across architectures (`arm`, `arm64`, `riscv`, `x86_64`).

## Linux Kernel, Device Drivers & Device Tree
- Follow `Documentation/process/coding-style.rst` for kernel C (8-column tabs,
  clean error paths, no dead code) and `Documentation/devicetree/bindings/dts-coding-style.rst`
  for Device Tree (property ordering, `status` last, 2-space YAML bindings).
- Prefer modern kernel APIs: managed resources (`devm_*`, `devm_mutex_init`),
  scope-based cleanup (`<linux/cleanup.h>` `guard()`, `scoped_guard()`,
  `__free()`), `regmap`, `device_property_*` / `fwnode`, `dev_err_probe()` for
  `-EPROBE_DEFER`, and void `remove()` callbacks.
- Ensure 64-bit time / Y2038 safety (`time64_t`, `ktime_t`) and strict kernel
  locking discipline across both standard and real-time preemption models
  (never sleep in atomic or IRQ-disabled contexts, keep lock ordering
  consistent, avoid `raw_spinlock_t` unless strictly required, and never nest
  regular `spinlock_t` inside `raw_spinlock_t` or `preempt_disable()`).
- Validate all untrusted inputs (`ioctl`, `sysfs`, DMA descriptors), guard
  against integer overflows, and zero struct padding before `copy_to_user()`.
- Validate kernel patches with `scripts/checkpatch.pl --strict` and Device Tree
  changes with `make dtbs`, `CHECK_DTBS=y` (`make dtbs_check`), and
  `make dt_binding_check`.
- Format commits with proper subsystem prefixes (`<arch>: dts: ...`,
  `<subsystem>: <driver>: ...`), imperative subjects, ~72-character wrapped
  bodies, linear non-merge history, `--base=<commit>`, and cover-letter `v2+`
  changelogs for upstream series.
- Follow `Documentation/process/coding-assistants.rst` and
  `Documentation/process/generated-content.rst` for kernel contributions:
  AI agents must NOT add `Signed-off-by:` DCO tags or send patches/emails
  autonomously (only the human submitter certifies DCO after reviewing code and
  `GPL-2.0-only`/SPDX compliance); disclose meaningful tool/AI-generated
  content in changelogs/cover letters, and explicitly state anything that could
  not be built, tested, or reproduced.

## Yocto Project Build System, BSP & Root Filesystem
- Check the workspace's target Yocto release (`LAYERSERIES_COMPAT`,
  `bitbake --version`, `kas`/manifests) and local layer metadata before editing
  or applying version-sensitive syntax; prefer primary documentation
  (`docs.yoctoproject.org`, `docs.yoctoproject.org/bitbake/`,
  `git.openembedded.org`, `layers.openembedded.org`) over third-party snippets,
  and verify current LTS/CVE/security status online when asked.
- Inspect BitBake state (`bitbake-layers`, `bitbake-getvar`/`bitbake -e`,
  `bitbake -g`, `bitbake-diffsigs`, `oe-pkgdata-util`) before editing recipes
  or wiping `tmp/`/`sstate-cache/`; never assume `TMPDIR` is `tmp/` or that
  layer directory names equal `BBFILE_COLLECTIONS` names.
- Follow the OpenEmbedded Recipe Style Guide (standard variable ordering,
  modern colon override syntax `:append`/`:remove`/`:prepend`, and Styhead 5.1+
  `UNPACKDIR` conventions where `S = "${WORKDIR}"` is disallowed and Whinlatter
  5.3+ defaults Git `S` to `${UNPACKDIR}/${BP}`); lint recipes with `oelint-adv`.
- Format Yocto commits as `<recipe-or-component>: <summary>` and include a
  valid `Upstream-Status:` tag (plus `CVE:` when applicable) in every recipe
  `.patch`, targeting `master` first and validating with `patchtest`. Both
  commits and recipe `.patch` files require `Signed-off-by:` DCO before
  submission, certified by the human submitter (AI agents must NOT auto-add
  `Signed-off-by:` or send emails autonomously).
- Keep BSP, distro, and software layers cleanly separated and compliant with
  `yocto-check-layer`.
- Pin all `SRCREV` values and tarball `SRC_URI[sha256sum]` hashes; never ship
  `${AUTOREV}` or insecure `IMAGE_FEATURES` (`debug-tweaks`,
  `allow-empty-password`, `empty-root-password`, `allow-root-login`) in
  production images.
- Prefer `systemd` drop-in files (`*.conf.d/`) over replacing upstream units.
- Minimize image footprint via `PACKAGECONFIG` and targeted subpackages,
  without removing utilities required by runtime scripts or target applications.
- Document CVE dispositions with `CVE_STATUS` (never deprecated
  `CVE_CHECK_IGNORE`), and do not add `INSANE_SKIP` without fixing the root
  cause or documenting an explicit justification.

## Cybersecurity, OTA & Supply-Chain Integrity
- Apply least privilege: run target services as dedicated non-root users with
  `systemd` sandboxing, disable root SSH login and unused network services in
  production, and keep debug kernel configs (`CONFIG_KASAN`, `CONFIG_DEVMEM`)
  and insecure `IMAGE_FEATURES` (`debug-tweaks`, `allow-empty-password`,
  `empty-root-password`, `allow-root-login`) out of release builds.
- Preserve verified/secure boot chains (signed FIT configurations with
  `required = "conf"`, TF-A/OpenSBI/UEFI CoT, read-only rootfs / `dm-verity`),
  design atomic A/B updates with bootcount rollback (never mutate live rootfs
  in place), verify flashed images (`bmaptool` + readback checksums) and
  per-device provisioning, and generate signed reproducible release artifacts
  with SPDX SBOM + CVE/VEX reports.
- Never commit credentials, private SSH keys, internal secrets, or machine-only
  temporary artifacts into version control, and never pass secrets in process
  arguments or shared multi-agent briefs.

## Bash & Linux Userspace Development
- Shell scripts targeting Bash must use `set -euo pipefail`, safe quoting,
  arrays for dynamic command flags, atomic temp files (`mktemp`), and
  single-run `EXIT` cleanup traps (for POSIX `/bin/sh` / BusyBox `ash`, use
  `set -eu`, avoid Bashisms, and trap `EXIT HUP INT TERM` with single-run
  guard). Verify with `bash -n`/`sh -n`, `shellcheck -x`, and `shfmt`.
- Userspace C/C++ applications and libraries must follow project formatting
  (`clang-format`), compile cleanly with `-Wall -Wextra`, enable 64-bit
  time/file offsets consistently across legacy 32-bit glibc targets (`arm`,
  `i386`: `_FILE_OFFSET_BITS=64`, `_TIME_BITS=64`), check all syscall/library
  return values, use `CLOCK_MONOTONIC` for timeouts, apply standard compiler
  hardening flags, and enforce `SONAME`/symbol visibility (`-fvisibility=hidden`)
  plus `.pc` packaging for shared libraries.

## Multi-Agent, Build & Hardware Safety
- Never run two BitBake invocations against the same `build/` directory
  concurrently; assign one builder/verifier owner per build tree.
- Never let multiple agents access, flash, or reboot the same physical target
  board simultaneously; serialize hardware-in-the-loop (HIL) actions through
  one verifier agent.
