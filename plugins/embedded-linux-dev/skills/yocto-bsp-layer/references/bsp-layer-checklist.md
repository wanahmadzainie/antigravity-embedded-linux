# Yocto BSP Layer Compliance Checklist

## Syntax, Style & Policy
- [ ] Follows OpenEmbedded Recipe Style Guide (standard variable ordering:
      `SUMMARY` -> `LICENSE` -> `LIC_FILES_CHKSUM` -> `DEPENDS` -> `SRC_URI` ->
      `S` -> `inherit` -> tasks -> `FILES`/`RDEPENDS`; passes `oelint-adv`)
- [ ] Modern colon override syntax used everywhere (`:append`, `:prepend`,
      `:remove`, `FILES:${PN}`, `RDEPENDS:${PN}`)
- [ ] `bbappend` files use version wildcards intentionally (`%`) or match exact
      target recipe versions with zero dangling `.bbappend` errors (avoid
      masking via `BB_DANGLINGAPPENDS_WARNONLY`)
- [ ] `LAYERDEPENDS_<layer>` uses `BBFILE_COLLECTIONS` collection names (not
      directory names) and `LAYERSERIES_COMPAT_<layer>` lists only tested series
- [ ] Board RAM/storage variants (`emmc`, `nand`, `qspi`, RAM sizes) have
      distinct machine configs/DTBs without cross-variant leakage
- [ ] No distro-wide variables (`DISTRO_FEATURES`, `INHERIT`, global
      `IMAGE_INSTALL`) leaked into `conf/machine/*.conf`
- [ ] Every recipe/patch includes valid `LICENSE`, `LIC_FILES_CHKSUM`, and
      `Upstream-Status:` tag (plus human-certified `Signed-off-by:` DCO before
      submission) in `.patch` headers

## Reproducibility & QA
- [ ] All Git `SRC_URI` entries pin `branch=` and explicit `SRCREV`, and all
      tarball/file downloads pin `SRC_URI[sha256sum]`
- [ ] `UNPACKDIR` / `S` conventions match the target Yocto release (Styhead 5.1+
      disallows `S = "${WORKDIR}"` and uses `UNPACKDIR`; Whinlatter 5.3+
      defaults Git `S` to `${UNPACKDIR}/${BP}`; Scarthgap 5.0 LTS uses `WORKDIR`)
- [ ] No `INSANE_SKIP` added to mask `already-stripped`, `ldflags`,
      `file-rdeps`, or `32bit-time` without fixing root cause (or documenting
      unavoidable prebuilt vendor binaries)
- [ ] `yocto-check-layer` passes with zero errors
- [ ] Newly deployed kernel/DTB artifacts under `tmp*/deploy/images/<machine>/`
      match what the bootloader actually loads on target
- [ ] Build succeeds from clean `sstate` / fresh `tmp/` without host-tool leaks
