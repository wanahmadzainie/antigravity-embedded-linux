# Bootloader & Early Firmware Sign-Off Checklist

## Bring-Up & Structure
- [ ] `CONFIG_OF_UPSTREAM` used where supported; `*-u-boot.dtsi` contains only
      bootloader-specific deltas and `bootph-*` tags
- [ ] `savedefconfig` kept minimal with no unused commands/drivers left enabled
- [ ] DRAM size, bus width, and timing verified via memory test before OS boot
- [ ] Redundant bootloader environment (`CONFIG_ENV_REDUNDANT` — formerly
      `CONFIG_SYS_REDUNDAND_ENVIRONMENT` on U-Boot `< 2025.10` — paired with
      `CONFIG_ENV_OFFSET_REDUND`) configured when persistent environment storage
      is used
- [ ] Watchdog started early in SPL/U-Boot and handed off seamlessly to Linux

## Verified Boot & Production Lockdown
- [ ] FIT image signatures enforced over full `configurations` nodes
      (`required = "conf";` via `mkimage -r`) and unsigned legacy/raw boot
      paths (`CONFIG_LEGACY_IMAGE_FORMAT=n`) disabled
- [ ] Public verification keys stored in read-only/authenticated bootloader DTB
      (never loaded from writable storage)
- [ ] Interactive U-Boot prompt locked (compile-time `CONFIG_BOOTDELAY=-2` +
      `CONFIG_CMDLINE=n`, or `CONFIG_AUTOBOOT_KEYED` + `CONFIG_BOOT_RETRY`),
      writable env restricted (`CONFIG_ENV_WRITEABLE_LIST`), and debug/RAM-modify
      commands (`md`, `mw`, `ums`, `tftp`) disabled in production builds
- [ ] `CONFIG_BOOTCOUNT_LIMIT` tested end-to-end: failed boots trigger
      `altbootcmd` / fallback slot, and healthy boots reset `bootcount` to `0`
      from userspace
