---
name: bootloader-firmware
description: >-
  Use this skill when porting, configuring, securing, or debugging embedded
  Linux bootloaders and early firmware (U-Boot, SPL/TPL, TF-A, OpenSBI, UEFI,
  FIT images, bootstd, OF_UPSTREAM, and bootcount/recovery).
---

# Bootloader & Early Firmware Engineering

Build clean, maintainable, and secure early boot chains across `arm`, `arm64`,
`riscv`, and `x86_64` platforms.

## 1. U-Boot Board Porting & Device Tree Alignment
1. **Upstream Device Trees (`CONFIG_OF_UPSTREAM`):**
   - Prefer `CONFIG_OF_UPSTREAM` to reuse upstream Linux kernel `.dts`/`.dtsi`
     sources directly instead of maintaining forked U-Boot DT copies.
   - Keep bootloader-only additions minimal in `<board>-u-boot.dtsi`.
2. **Standard Boot-Phase Tags (`bootph-*`):**
   - Use standard boot-phase properties so `fdtgrep` retains required console,
     clock, pinmux, and DRAM/storage nodes in early stages: `bootph-all`
     (replaces `u-boot,dm-pre-reloc`), `bootph-pre-ram` (`u-boot,dm-spl`, SPL),
     `bootph-pre-sram` (`u-boot,dm-tpl`, TPL), and `bootph-some-ram`
     (`u-boot,dm-pre-proper`, U-Boot proper pre-reloc only).
   - Tag **all ancestor nodes up to `/`** (e.g., `soc`, parent I2C/SPI bus)
     with the matching `bootph-*` property or `fdtgrep` strips the subtree.
3. **Standard Boot (`bootstd`):**
   - Prefer U-Boot `bootstd` (`bootdev`, `bootmeth`, `bootflow`, `extlinux.conf`,
     or EFI boot) over fragile hand-written legacy shell `distro_bootcmd`
     macros.

## 2. Early Firmware Chain & FIT Packaging
1. **Multi-Stage Boot Integration:**
   - **ARM / ARM64 / RISC-V:** Coordinate BootROM -> SPL/TPL -> TF-A
     (`BL1`/`BL2`/`BL31` PSCI/`BL32` OP-TEE/`BL33`) or OpenSBI (`HSM`/`SRST`)
     -> U-Boot proper / UEFI (Arm SystemReady EBBR/SBBR) using `binman` image
     descriptions where supported.
   - **`x86_64` / UEFI:** Coordinate coreboot or EDK2 UEFI with Secure Boot
     (`PK`/`KEK`/`db`) -> signed `shim` -> GRUB / `systemd-boot` / Unified
     Kernel Image (UKI).
2. **FIT Images & Verified Boot:**
   - Package kernel, DTB(s), and initramfs/ramdisk in a Flat Image Tree
     (`.its` -> `.itb`) with cryptographic signatures (`CONFIG_FIT_SIGNATURE`,
     RSA/ECDSA public keys embedded in the authenticated U-Boot control DTB).
   - Enforce signature verification over **configurations** by marking the key
     node `required = "conf";` (`mkimage -r`) to prevent mix-and-match attacks,
     and disable unsigned legacy bypasses (`CONFIG_LEGACY_IMAGE_FORMAT=n`,
     restrict raw `booti`/`bootz` in production).

## 3. Resilience, Recovery & Lockdown
1. **Boot Counting & Automatic Fallback:**
   - Enable `CONFIG_BOOTCOUNT_LIMIT` backed by reliable storage (RTC scratch
     register, SRAM/NVRAM, or redundant environment) with `bootlimit` and
     `altbootcmd` for A/B slot rollback; reset `bootcount` to `0` from
     userspace only after post-boot health verification succeeds.
2. **Flashing & Recovery Paths:**
   - Enable DFU, Fastboot, or TFTP/NFS only in development/recovery builds; in
     production releases set compile-time `CONFIG_BOOTDELAY=-2`, disable
     `CONFIG_CMDLINE` (or enforce `CONFIG_AUTOBOOT_KEYED` + `CONFIG_BOOT_RETRY`
     / `CONFIG_RESET_TO_RETRY`), restrict writable env
     (`CONFIG_ENV_WRITEABLE_LIST` or disable persistent env), and remove
     memory-peek/USB/network commands (`md`/`mw`/`ums`/`tftp`).

## Verification Steps
```bash
# Build U-Boot for a target defconfig (U-Boot selects arch from defconfig; do not pass ARCH=arm64)
make CROSS_COMPILE=<prefix> <board>_defconfig
make CROSS_COMPILE=<prefix> -j"$(nproc)"

# Inspect FIT structure and verify required configuration signatures on host
dumpimage -l fitImage
fit_check_sign -f fitImage -k u-boot.dtb [-c <conf-name>]

# Upstream U-Boot patchset checks (human-certified DCO Signed-off-by, style, per-commit build)
./scripts/checkpatch.pl --strict --git <base>..HEAD
./tools/buildman/buildman -b <branch> <board>
b4 prep --auto-to-cc && b4 prep --check && b4 send --dry-run
# (Or standalone `patman send --dry-run` from `patch-manager`; in-tree `./tools/patman/patman` was stubbed in U-Boot >= 2026.07)
```

See [references/bootloader-checklist.md](./references/bootloader-checklist.md)
for SPL/TF-A/U-Boot sign-off checks.
