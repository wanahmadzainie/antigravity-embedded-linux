---
name: embedded-linux-security
description: >-
  Use this skill when hardening an embedded Linux platform, configuring
  verified/secure boot, dm-verity, kernel/sysctl hardening, SELinux or AppArmor,
  auditd, CIS/IEC 62443 compliance audits, or triaging Yocto SBOM and CVE
  reports.
---

# Embedded Linux Security & Hardening

Harden embedded Linux systems in depth across boot chain, kernel, root
filesystem, services, and software supply chain without breaking deterministic
runtime or field recoverability.

## 1. Boot Chain & Storage Integrity
1. **Verified / Secure Boot:**
   - Enable hardware root-of-trust (SoC ROM boot auth, TF-A / OpenSBI Chain
     of Trust, UEFI Secure Boot), hardware anti-rollback counters (OTP/eFuse,
     TF-A `NV_CTR`, or TPM NV), and U-Boot verified FIT images
     (`CONFIG_FIT_SIGNATURE`, `UBOOT_SIGN_ENABLE`).
   - Enforce FIT **configuration** signing (`required = "conf";` in the
     authenticated U-Boot control DTB, `FIT_SIGN_INDIVIDUAL = "0"` in Yocto)
     and disable legacy/unsigned boot bypass (`CONFIG_LEGACY_IMAGE_FORMAT=n`).
   - Lock down interactive bootloader console bypass (compile-time
     `CONFIG_BOOTDELAY=-2` + `CONFIG_CMDLINE=n` or authenticated stop) and
     remove unused boot commands (`ums`, `tftp`, `md`/`mw`) in release builds.
2. **Root Filesystem & Data-at-Rest Protection:**
   - Prefer `read-only-rootfs` (SquashFS/EROFS + `dm-verity` or signed flash
     volumes): deliver the `dm-verity` `roothash=` strictly from the signed
     boot chain (FIT initramfs/cmdline/UKI, never unsigned storage) and set
     `restart_on_corruption` or `panic_on_corruption` (e.g.,
     `systemd.verity_root_options=restart-on-corruption`) so corruption
     triggers A/B rollback.
   - Mount separate writable data/var partitions `nodev,nosuid` (and `noexec`
     where feasible); seal `dm-crypt`/LUKS or `fscrypt` keys with hardware RoT
     (TPM 2.0 PCRs / OP-TEE HUK) when protecting sensitive data at rest.

## 2. Kernel & OS Hardening
1. **Kernel Config & Runtime `sysctl`:**
   - Enable `CONFIG_STRICT_KERNEL_RWX`, `CONFIG_STRICT_MODULE_RWX` +
     `CONFIG_MODULE_SIG_FORCE` (or `CONFIG_MODULES=n`),
     `CONFIG_STACKPROTECTOR_STRONG`, `CONFIG_HARDENED_USERCOPY`,
     `CONFIG_FORTIFY_SOURCE`, `CONFIG_RANDOMIZE_BASE` (where supported), and
     `CONFIG_DEVMEM=n` (only use `CONFIG_STRICT_DEVMEM=y` +
     `CONFIG_IO_STRICT_DEVMEM=y` if `/dev/mem` is unavoidable); keep debug
     options (`CONFIG_KASAN`, `CONFIG_DEBUG_FS=y` without
     `CONFIG_DEBUG_FS_ALLOW_NONE`, `CONFIG_MAGIC_SYSRQ`) out of production.
   - Persist `sysctl` hardening in `/etc/sysctl.d/*.conf` (`fs.suid_dumpable=0`,
     `fs.protected_hardlinks=1`, `fs.protected_symlinks=1`,
     `fs.protected_fifos=2`, `fs.protected_regular=2`,
     `kernel.randomize_va_space=2`, `kernel.kptr_restrict=2`,
     `kernel.dmesg_restrict=1`, `kernel.unprivileged_bpf_disabled=1`,
     `kernel.yama.ptrace_scope=1`, `net.ipv4.conf.all.rp_filter=1`, and
     `net.ipv4.conf.default.rp_filter=1` — or `=2` for asymmetric multi-homed
     routing).
2. **Mandatory Access Control, `systemd` Sandboxing & Auditing:**
   - Validate SELinux (`enforcing`, zero unexpected `avc: denied` in `ausearch`)
     or AppArmor profiles on real workloads before locking policy.
   - Harden custom `systemd` services via drop-ins (`NoNewPrivileges=yes`,
     `ProtectSystem=strict`, `ReadWritePaths=`, `PrivateTmp=yes`,
     `PrivateDevices=yes`, `ProtectKernelTunables=yes`,
     `ProtectKernelModules=yes`, `ProtectControlGroups=yes`,
     `MemoryDenyWriteExecute=yes`, `SystemCallFilter=@system-service`,
     `CapabilityBoundingSet=`).
   - Enforce a default-deny host firewall policy (`nftables`/`iptables`) where
     product requirements allow, documenting every explicitly permitted network
     service and port.
   - In `auditd`, load rules via `augenrules --load`, place `-e 2` (immutable
     mode) strictly last in `/etc/audit/rules.d/` (e.g., `99-finalize.rules`),
     and align `admin_space_left_action`, `disk_full_action`, and
     `disk_error_action` with field availability policy (avoid bricking
     headless devices with `halt`/`single`).

## 3. Compliance Auditing & Vulnerability Management
1. **CIS / IEC 62443 Audits:**
   - Separate genuine target hardening gaps from embedded platform deviations
     (e.g., `opkg`/stripped rootfs without `rpm`/`dpkg`, U-Boot/OpenSBI/UEFI
     vs. GRUB, unbuilt kernel modules, disabled IPv6, colon-named flash mounts
     skipped by `df --local`, `/tmp` `noexec` execution).
   - Never weaken runtime availability silently: verify critical service users,
     watchdogs, and application dependencies survive every hardening change.
2. **SBOM, License Compliance & CVE Triage (Yocto):**
   - Generate SPDX SBOM (`create-spdx`), license manifests, and CVE/VEX reports
     (`cve-check` on Scarthgap 5.0–Whinlatter 5.3, offline `vex` on Styhead 5.1+,
     or `sbom-cve-check` via `OE_FRAGMENTS += "core/yocto/sbom-cve-check"` on
     Wrynose 6.0 LTS / `master`) for every release. Keep SBOMs tied to exact
     build configuration and source refs — never hand-edit generated SBOMs as
     the source of truth.
   - Explicitly distinguish **recipe name**, **source package name**,
     **runtime/binary package name**, and **CVE product/vendor (CPE) name** —
     never treat them as interchangeable. Verify current CVE/advisory status
     online when triaging live vulnerabilities.
   - Prefer recipe upgrades or upstream patch backports over exclusions; when a
     CVE is genuinely not applicable, document whether the vulnerable code is
     built, packaged, installed, reachable, and enabled via
     `CVE_STATUS[CVE-YYYY-NNNNN] = "<detail>: <rationale>"` using valid
     `CVE_CHECK_STATUSMAP` keywords (e.g., `not-applicable-config`,
     `cpe-incorrect`, `fixed-version` — never deprecated `CVE_CHECK_IGNORE`).
   - Verify `LICENSE`, `LIC_FILES_CHKSUM`, package-level license overrides, and
     `INCOMPATIBLE_LICENSE` policies against upstream license files before
     release.

## 4. Target Verification Commands
```bash
# Verify mount options, dm-verity, runtime sysctl, MAC, auditd, and service sandboxing
findmnt -o TARGET,FSTYPE,OPTIONS
dmsetup status 2>/dev/null || true   # confirm verity 'V' (valid) when dm-verity is active
sysctl kernel.kptr_restrict kernel.dmesg_restrict kernel.randomize_va_space fs.suid_dumpable
getenforce 2>/dev/null || aa-status 2>/dev/null || true
auditctl -s && (ausearch -m AVC -ts boot || true)  # ausearch exits 1 when <no matches> (clean)
systemd-analyze security
```

See [references/security-hardening-checklist.md](./references/security-hardening-checklist.md)
for a release security sign-off checklist.
