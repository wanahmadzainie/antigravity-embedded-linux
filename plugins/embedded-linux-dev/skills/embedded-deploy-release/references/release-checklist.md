# Deployment & Release Sign-Off Reference

## Flashing Method Quick Lookup

| Target Media / Stage | Standard Tooling | Verification |
| :--- | :--- | :--- |
| **eMMC / SD / NVMe** | `bmaptool copy --bmap` (`.wic` + `.wic.bmap`) | Source block SHA-256 on write; post-`sync` readback verify for factory runs |
| **QSPI / SPI-NOR** | `flashcp -v` / U-Boot `sf update` (`mtd_debug write` only after `flash_erase`) | Read-back hash or `flashcp -v` verify |
| **Raw NAND (non-UBI)** | `flash_erase` + `nandwrite -p` (SPL/U-Boot/kernel/DTB only; never `.ubi`) | `nanddump` / read-back hash + boot check |
| **UBI / UBIFS on NAND** | `ubiformat /dev/mtdX -f <image>.ubi`, `ubiupdatevol /dev/ubiX_Y <rootfs>.ubifs` | UBI CRC / `ubihealthd` / mount check |
| **USB Factory / Recovery** | `dfu-util`, `fastboot`, U-Boot `ums`, vendor tools (NXP `uuu`, `STM32CubeProgrammer` + `FlashLayout*.tsv`) | Partition checksum + boot verification |
| **Dev Rapid Iteration** | U-Boot `tftp` + `nfs` rootfs (`devtool deploy-target`) | `uname -a`, DTB compatible, `dmesg` |

## Release Promotion Checklist
- [ ] All layers, `SRCREV`s, and `kas`/`bitbake-setup` configs pinned to immutable commits
- [ ] `debug-tweaks`, `allow-empty-password`, `empty-root-password`, `allow-root-login`,
      `ptest-pkgs`, and dev-only kernel/rootfs fragments excluded
- [ ] Zero baked-in private keys, credentials, or machine-specific secrets in the image
- [ ] Automated QEMU `testimage` / `ptest` and serialized HIL sign-off suite passed
- [ ] Release bundle includes `.manifest`, SPDX SBOM, CVE/VEX report, and signed `SHA256SUMS`
- [ ] Target block device/recovery method verified before flashing; serial boot checkpoints (BootROM/U-Boot/kernel/DTB/rootfs/services) and OTA upgrade/rollback path passed on physical hardware
