---
name: embedded-deploy-release
description: >-
  Use this skill when flashing, provisioning, packaging, signing, or deploying
  embedded Linux images and Yocto Project releases (bmaptool, wic, TFTP/NFS,
  fastboot, DFU, MTD/UBI, per-device provisioning, reproducible builds, and
  headless CI/CD release pipelines).
---

# Embedded Linux Deployment, Provisioning & Release Engineering

Deliver reproducible, verifiable, and factory-safe Yocto Project builds from
developer benches and CI/CD pipelines to production hardware.

## 1. Development & Factory Flashing
1. **Safety-First Pre-Flash Checks & Artifact Discovery:**
   - Flashing can permanently erase host disks or brick targets. Before running
     any write command, confirm board model, `MACHINE`, storage medium, exact
     artifact path, and recovery method.
   - Locate artifacts under the real `TMPDIR` (`tmp*/deploy/images/<machine>/`,
     distinguishing convenience symlinks from timestamped outputs) using
     [scripts/find_yocto_artifacts.py](./scripts/find_yocto_artifacts.py).
   - Never guess `/dev/sdX` or `/dev/mmcblkX`: confirm removable media via
     `lsblk` (including unplug/replug comparison), unmount auto-mounted
     partitions first, and never flash compressed images directly unless the
     flashing tool natively supports that compression.
2. **Block Storage (`eMMC`, `SD`, `NVMe`, `USB`):**
   - Generate `.wic` images paired with `.wic.bmap` (`IMAGE_FSTYPES += "wic.zst wic.bmap"`)
     and flash via `bmaptool` (writes only mapped blocks while verifying source
     block SHA-256 checksums), performing post-`sync` readback verification on
     factory/pilot runs (`bmaptool copy` does not read back from the target
     device automatically).
   - Avoid raw `dd` in scripts unless paired with explicit block-device safety
     checks (`lsblk`, refuse root disk), `conv=fsync`, and read-back checksum
     verification.
3. **Raw Flash (`QSPI/NOR`, `NAND`, `UBI/UBIFS`):**
   - Use standard `mtd-utils` matching the media layer: `flashcp -v` (or
     `flash_erase` + `mtd_debug write`) for SPI-NOR, `flash_erase` +
     `nandwrite -p` for raw non-UBI NAND partitions, `ubiformat` for `.ubi`
     images (never `nandwrite`, which destroys UBI erase counters), and
     `ubiupdatevol` for UBIFS volumes, respecting bad blocks and DT/bootloader
     ECC layouts.
4. **Network, USB Bootstrapping & Serial Boot Verification:**
   - Use `TFTP` (kernel/DTB/FIT) + `NFS` rootfs for fast bring-up/kernel
     iteration; use `fastboot`, `dfu-util`, or vendor USB loaders (e.g., NXP
     `uuu`, `STM32CubeProgrammer` with `FlashLayout*.tsv`) per board vendor docs
     for automated bench/factory flashing (do not assume vendor flows are
     interchangeable across SoCs).
   - Verify first boot on the serial console across all checkpoints: BootROM/SPL
     handoff -> U-Boot version & boot target -> kernel cmdline & DTB name ->
     rootfs mount -> login/service health -> network & application startup.

## 2. Secure Per-Device Provisioning
- Never bake shared private keys, device certificates, passwords, or
  machine-specific identifiers into shared rootfs images.
- Provision unique identity material (serial number, MAC addresses, device
  X.509 certificate/keypair in TPM/HSM/TEE, hardware RoT/OTP fuses) per unit
  at factory programming or authenticated first-boot.
- Lock debug interfaces (JTAG/SWD, interactive bootloader shell) only after
  verified boot and recovery paths are confirmed on pilot units.

## 3. Reproducible Release Packaging & Signing
- Pin all layer revisions (`bitbake-setup`/`kas` lockfiles) and `SRCREV`
  values; verify OE-Core built-in reproducibility (`SOURCE_DATE_EPOCH`,
  `DEBUG_PREFIX_MAP`) via `oe-selftest -r reproducible.ReproducibleTests.test_reproducible_builds`.
- Publish a self-contained, immutable release bundle per tag containing:
  - Bootloader, kernel/DTB/FIT, `.wic` + `.wic.bmap`, and OTA bundle (if used)
  - Image `.manifest`, SPDX SBOM (`*.spdx.json` on SPDX 3.0 or `*.spdx.tar.zst`
    on SPDX 2.2), CVE/VEX report (`cve-check` / `vex` / `sbom-cve-check`), and
    SDK/eSDK archives
  - `SHA256SUMS` with a detached signature from an isolated offline/HSM key

## 4. Headless CI/CD Build-Test-Release Pipeline
1. Run containerized `bitbake-setup` / `kas` builds with persistent `DL_DIR`,
   `SSTATE_DIR`, and `BB_HASHSERVE` (never concurrent BitBake in one `build/`).
2. Gate release promotion on automated checks: `oelint-adv`, `yocto-check-layer`,
   `runqemu` / `bitbake -c testimage` (including `ptest`), SBOM/CVE gate, and
   serialized HIL validation before signing and publishing.

## 5. Verification Commands
```bash
# Discover deploy artifacts across default or custom TMPDIR layouts
python3 -B <skill-dir>/scripts/find_yocto_artifacts.py <build-dir> --machine <machine>

# Verify target block device, unmount partitions, flash .wic with bmaptool, sync, and optionally verify readback
lsblk /dev/<target-blkdev>
sudo umount /dev/<target-blkdev>* 2>/dev/null || true
sudo bmaptool copy --bmap <image>.wic.bmap <image>.wic.zst /dev/<target-blkdev>
sync
# Optional factory readback verify (after dropping page cache or re-opening block device):
# sudo sh -c 'echo 3 > /proc/sys/vm/drop_caches'
# sudo bmaptool copy --bmap <image>.wic.bmap /dev/<target-blkdev> /dev/null

# Generate checksums over exact release artifacts and create/verify detached signature
sha256sum <image>.wic.zst <image>.wic.bmap <image>.manifest <sbom> [ota-bundle] > SHA256SUMS
sha256sum -c SHA256SUMS
gpg --detach-sign --armor SHA256SUMS && gpg --verify SHA256SUMS.asc SHA256SUMS

# Headless reproducible build via kas
kas build kas/<machine>-release.yml
```

See [references/release-checklist.md](./references/release-checklist.md) for a
flashing method lookup table and release sign-off checklist.
