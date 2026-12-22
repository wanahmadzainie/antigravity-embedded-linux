---
name: ota-update-recovery
description: >-
  Use this skill when designing, implementing, or testing atomic Over-The-Air
  (OTA) software updates, A/B partitioning, RAUC/SWUpdate/Mender/OSTree
  integration, cryptographic update signing, or automatic boot-failure rollback.
---

# Atomic OTA Updates, A/B Partitioning & Recovery

Design field-safe, power-loss-resilient software updates so no interrupted
download, corrupted image, or crashing application can brick a deployed device.

## 1. Partitioning & Update Architecture
1. **A/B Redundant Slot Layout (Never Mutate Live Rootfs):**
   - Partition storage into symmetric `Slot A` and `Slot B` rootfs (and kernel/
     boot partitions when not bundled in rootfs), plus a separate **persistent
     data partition** (`/data` or `/var`) for configuration, credentials, and
     application state.
   - Keep `Slot A` and `Slot B` read-only (SquashFS/EROFS + `dm-verity` or
     read-only ext4/UBIFS) so updates are deterministic and verifiable.
   - Update bootloaders/firmware atomically (never overwrite live SPL/U-Boot in
     place): use eMMC hardware boot partitions (`mmcblk0boot0`/`boot1` +
     `EXT_CSD[179]` `PARTITION_CONFIG`, e.g., RAUC `boot-emmc`), dual-bank
     SPI-NOR, or UEFI Capsule / TF-A PSA FWU.
   - For persistent `/data` writes, use power-loss-safe atomic replacement
     (`write tmp -> fsync(fd) -> rename -> fsync(parent_dir)`). If using an
     `overlayfs` upperdir on `/etc`, guard against stale upperdir files
     silently shadowing security/config fixes shipped in the new rootfs slot.
2. **Choose the Right Update Framework:**
   - **RAUC:** Clean, secure bundle engine (`.raucb`, X.509/CMS signatures,
     strong Yocto `meta-rauc` support, backend-agnostic).
   - **SWUpdate:** Lightweight, streaming-capable, supports A/B and single-copy
     recovery modes (`meta-swupdate`).
   - **Mender:** Integrated client + fleet-management server with staged
     rollouts (`meta-mender`).
   - **OSTree:** Atomic filesystem-tree commits for delta-efficient updates.

## 2. Cryptographic Integrity, Key Lifecycle & Anti-Rollback
1. **Verify Before Writing & Plan Key Rotation:**
   - Sign all update bundles on an isolated signing host using hardware-backed
     or offline release keys; verify bundle signatures and target compatibility
     strings on the device **before** flashing the inactive slot.
   - Design for key rotation and revocation (intermediate CA or dual-trust CA
     transition + CRL) and account for dead/missing RTCs booting at 1970 so
     X.509 `notBefore` checks do not permanently reject valid bundles (sync
     time before verify or configure certificate validity policy).
2. **Anti-Rollback Protection:**
   - Enforce minimum allowed firmware/version counters (software policy +
     hardware monotonic/OTP counters where available) to block downgrade
     attacks to vulnerable releases.

## 3. Boot Assessment & Automatic Rollback
1. **Bootloader Counter (`bootcount` / `altbootcmd`) & Watchdog Handoff:**
   - On slot switch, arm the bootloader retry counter (e.g., `bootlimit=3` +
     `altbootcmd` in U-Boot `CONFIG_BOOTCOUNT_LIMIT`, or `systemd-boot` tries
     counter), backed by hardware storage (RTC/SRAM/PMIC) or redundant env
     (`CONFIG_ENV_REDUNDANT` — formerly `CONFIG_SYS_REDUNDAND_ENVIRONMENT` on
     U-Boot `< 2025.10` — paired with `CONFIG_BOOTCOUNT_ENV`, updating env only
     during upgrades to avoid flash wear).
   - Maintain an unbroken **bootloader -> kernel -> `systemd` watchdog handoff**
     (arm HW WDT in U-Boot, enable `CONFIG_WATCHDOG_HANDLE_BOOT_ENABLED=y` with
     a finite `CONFIG_WATCHDOG_OPEN_TIMEOUT=<sec>` / `watchdog.open_timeout=<sec>`
     so the kernel stops pinging if userspace hangs before opening
     `/dev/watchdog`, and configure `systemd` `RuntimeWatchdogSec=` /
     `RebootWatchdogSec=`) so early kernel/init hangs reliably reboot into
     `bootcount` rollback.
2. **Userspace Health Verification (`systemd`):**
   - Gate slot confirmation behind `systemd-boot-check-no-failures.service` ->
     `boot-complete.target` -> `systemd-bless-boot.service` (or
     `rauc status mark-good` / `mender-update commit` on Mender 4.x, `mender commit`
     on 3.x) plus application-level health probes (network reachability,
     critical daemon startup, schema migrations).
   - Ensure persistent `/data` schema migrations are **backward-compatible**
     with the previous slot in case of rollback!

## Verification Steps
1. Test normal `A -> B` and `B -> A` upgrades end-to-end.
2. Inject a power-cut during flashing and verify the active slot remains intact.
3. Deploy a deliberately failing test image (broken critical service or kernel
   panic) and confirm automatic rollback restores the known-good slot cleanly.

```bash
# Example on-target verification (use the command set matching your OTA framework)
rauc info <bundle>.raucb && rauc status --detailed
fw_printenv BOOT_ORDER BOOT_A_LEFT BOOT_B_LEFT                   # RAUC U-Boot slot state
# fw_printenv bootcount bootlimit altbootcmd upgrade_available   # CONFIG_BOOTCOUNT_ENV / Mender / SWUpdate
systemctl is-system-running || true
systemctl status boot-complete.target --no-pager
```

See [references/ota-checklist.md](./references/ota-checklist.md) for pre-release
OTA resilience checks.
