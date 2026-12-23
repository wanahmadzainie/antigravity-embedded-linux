---
name: yocto-bsp-layer
description: >-
  Use this skill when creating, maintaining, or submitting patches to a Yocto
  Project / OpenEmbedded layer (meta-<bsp>), machine configuration,
  kernel/U-Boot/TF-A/OpenSBI recipes or bbappends, disk/flash layouts, and
  community patch reviews (patchtest, Upstream-Status, git send-email).
---

# Yocto Project BSP Layer Development

Keep BSP layers modular, upstream-aligned, and strictly scoped to hardware
enablement (separate from distro policy).

## Layer & Machine Structure
1. **Layer Metadata (`conf/layer.conf`):**
   - Set `BBFILE_COLLECTIONS`, `BBFILE_PATTERN`, `BBFILE_PRIORITY`,
     `LAYERSERIES_COMPAT_<layer>`, and `LAYERDEPENDS_<layer>` accurately for
     the target Yocto Project release series.
   - `LAYERDEPENDS_<layer>` references **collection names** from
     `BBFILE_COLLECTIONS`, not layer directory names; update
     `LAYERSERIES_COMPAT_<layer>` only after testing the layer on that series.
2. **Machine Configuration (`conf/machine/<board>.conf`):**
   - Include the appropriate architecture/SoC tune file (e.g.,
     `conf/machine/include/<arch>/tune-<cpu>.inc` or vendor SoC `.inc`), and
     factor shared SoC/family settings into `.inc` files.
   - Keep board RAM/storage variants distinct (do not mix `board`,
     `board-emmc`, and `board-nand` machine configs or DTBs).
   - Define `PREFERRED_PROVIDER_virtual/kernel`, `PREFERRED_PROVIDER_virtual/bootloader`,
     `KERNEL_IMAGETYPE`, `KERNEL_DEVICETREE`, `SERIAL_CONSOLES`, `MACHINE_FEATURES`,
     and `IMAGE_FSTYPES` (plus `WKS_FILE` for partitioned block media or flash
     image arguments where applicable).
3. **Kernel Recipe / `.bbappend` (`recipes-kernel/linux/`):**
   - Use `FILESEXTRAPATHS:prepend := "${THISDIR}/files:"`.
   - Distinguish `linux-yocto` (SCC metadata, `KERNEL_FEATURES`, fragments) from
     vendor kernels before applying `linux-yocto`-specific conventions; verify
     inherited classes in the active kernel recipe first.
   - Keep board patches ordered and minimal; place kernel config overrides in
     scoped `.cfg` fragments rather than replacing the full defconfig whenever
     possible. Use `bitbake -c menuconfig virtual/kernel` +
     `bitbake -c diffconfig virtual/kernel` only to explore/extract fragments —
     never hand-edit generated kernel build output as a permanent fix.
   - Verify effective `.config` in `${B}/.config` after `do_configure` and
     confirm the bootloader loads the newly deployed DTB under
     `tmp*/deploy/images/<machine>/` rather than a stale DTB on persistent media.
4. **Bootloader, Firmware & Verified Boot (`recipes-bsp/`):**
   - Pin exact `SRCREV` (never `${AUTOREV}` in release layers) and tarball
     `SRC_URI[sha256sum]` hashes for U-Boot, TF-A, OpenSBI, OP-TEE, UEFI, or
     firmware recipes.
   - Use `UBOOT_MACHINE` / `UBOOT_CONFIG` cleanly (prefer `CONFIG_OF_UPSTREAM`
     + `bootph-*` tags in U-Boot DTs). For verified FIT boot, use
     `kernel-fitimage` on Scarthgap 5.0 LTS–Walnascar 5.2, or the decoupled
     Whinlatter 5.3+ flow (`KERNEL_CLASSES += "kernel-fit-extra-artifacts"`
     paired with a `kernel-fit-image` recipe such as `linux-yocto-fitimage`,
     `FIT_UBOOT_ENV`, and `uboot-sign` / `UBOOT_SIGN_ENABLE`; set
     `FIT_ADDRESS_CELLS = "2"` on 64-bit targets with load addresses > 4 GiB).
     Sign production images with protected offline/HSM keys rather than
     `FIT_GENERATE_KEYS`.
   - Follow release-appropriate `UNPACKDIR` conventions: on Styhead 5.1–Walnascar
     5.2, `S = "${WORKDIR}"` is disallowed — use `S = "${UNPACKDIR}/git"` for
     Git sources, `S = "${UNPACKDIR}/${BP}"` for tarballs, or `S = "${UNPACKDIR}"`
     for local-only files; on Whinlatter 5.3+, `S = "${WORKDIR}/..."` is an error
     and explicit `S = ".../git"` should be dropped since Git unpacks into `${BP}`
     via `BB_GIT_DEFAULT_DESTSUFFIX` (on Scarthgap 5.0 LTS, continue using
     `${WORKDIR}`). Keep `LIC_FILES_CHKSUM` relative to `${S}` (reference
     `${UNPACKDIR}` only for auxiliary license files fetched outside `${S}`).
5. **Storage & Image Layouts (`wic/`):**
   - Define reproducible partition tables via `.wks` / `.wks.in` files for
     eMMC/SD/NVMe, or explicit flash volume layouts (e.g., SquashFS/EROFS/UBIFS)
     for raw flash.

## Verification & Upstream Submission
```bash
# 1. Verify BSP layer compliance (list target layer before --dependency so argparse does not consume it)
yocto-check-layer <path/to/meta-bsp> --dependency <dep-layer-paths> --machines <board>

# 2. Lint recipe style, variable ordering, and common pitfalls (oelint-adv expects explicit file paths)
find <path/to/meta-bsp> -type f \( -name '*.bb' -o -name '*.bbappend' -o -name '*.inc' -o -name '*.bbclass' -o -name '*.conf' \) -print0 | xargs -0 oelint-adv

# 3. Verify active providers, appends, and resolved machine/kernel DTBs
MACHINE=<board> bitbake-layers show-recipes virtual/kernel
MACHINE=<board> bitbake-layers show-appends
MACHINE=<board> bitbake -e virtual/kernel | grep -E '^(PREFERRED_PROVIDER_virtual/(kernel|bootloader)|KERNEL_DEVICETREE|SRC_URI)='

# 4. Build bootloader and kernel cleanly
MACHINE=<board> bitbake virtual/bootloader virtual/kernel

# 5. Validate formatted layer/recipe patches (scripts/patchtest requires meta-selftest + requirements.txt)
scripts/patchtest --directory /tmp/yocto-patches --repodir <path/to/repo>
```

See [references/bsp-layer-checklist.md](./references/bsp-layer-checklist.md)
for modern Yocto migration and QA checks, and
[references/patch-submission.md](./references/patch-submission.md) for Yocto /
OpenEmbedded Git commit format, `Upstream-Status:` values, `CVE:` tags, and
mailing-list (`git send-email`) workflow.
