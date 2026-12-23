# Yocto Build Failure Playbook

## 1. Parse & Layer Failures
- Inspect `bblayers.conf`, `conf/layer.conf`, `BBFILE_COLLECTIONS`,
  `BBFILE_PATTERN`, `BBFILE_PRIORITY`, and `LAYERSERIES_COMPAT_<layer>`.
- Run `bitbake-layers show-layers` and `bitbake-layers show-appends`.
- **`Layer depends on layer ... but this layer is not enabled`:** verify
  `LAYERDEPENDS_<layer>` uses collection names from `BBFILE_COLLECTIONS`, not
  directory names.
- **Override / syntax errors:** verify whether the target branch uses modern
  colon syntax (`:append`, `FILES:${PN}`) or legacy underscore syntax, and
  check missing `require`/`inherit` paths.

## 2. Missing Provider (`Nothing PROVIDES` / `Nothing RPROVIDES`)
- Run `bitbake-layers show-recipes <name>` and search layers for `PROVIDES`,
  `RPROVIDES`, `PREFERRED_PROVIDER_*`, `PREFERRED_VERSION_*`, and
  `COMPATIBLE_MACHINE`/`COMPATIBLE_HOST`.
- Distinguish **build-time** (`DEPENDS` -> `PROVIDES`) from **runtime**
  (`RDEPENDS` / `IMAGE_INSTALL` -> `RPROVIDES` / `PACKAGES`).
- Check `REQUIRED_DISTRO_FEATURES` / `SKIP_RECIPE` / `INCOMPATIBLE_LICENSE`
  exclusions printed during parsing.

## 3. Fetch Failures
- Inspect `SRC_URI`, `SRCREV`, `branch=`, `protocol=`, `SRC_URI[sha256sum]`,
  `BB_NO_NETWORK`, `BB_FETCH_PREMIRRORONLY`, `PREMIRRORS`, and proxy/SSH auth.
- For renamed upstream default branches (`master` -> `main`), update `branch=`
  explicitly in the recipe or `.bbappend` rather than using `nobranch=1`.
- Use `bitbake -c fetch -f <recipe>` only when forcing a clean re-fetch is
  specifically warranted.

## 4. Patch Failures
- Inspect `temp/log.do_patch`, `S`, `UNPACKDIR` vs `WORKDIR`, patch strip level
  (`striplevel=`), patch ordering in `SRC_URI`, and whether the fix already
  landed upstream.
- Refresh patches cleanly against the exact fetched revision (`devtool modify`
  / `devtool finish`) rather than hand-editing line numbers.

## 5. Configure, Compile & Install Failures
- Inspect `temp/log.do_configure`, `temp/log.do_compile`, `temp/log.do_install`,
  and the exact generated shell script `temp/run.do_<task>`.
- Verify the inherited build class matches upstream (`cmake`, `meson`,
  `autotools`, `cargo`, `go-mod`, etc.), check `DEPENDS` and `<tool>-native`,
  and inspect `${RECIPE_SYSROOT}` / `${RECIPE_SYSROOT_NATIVE}`.
- Never fix cross-compilation errors by pointing at host `/usr/include` or
  `/usr/lib` — that causes host contamination and breaks reproducibility.

## 6. Package & QA Failures (`do_package_qa`)
- **`installed-vs-shipped`:** inspect `${D}` (`find "$(bitbake-getvar -q --value -r <recipe> D)"`),
  `PACKAGES` order, and `FILES:${PN}*`; ship needed files or remove unused build
  artifacts in `do_install:append`.
- **`file-rdeps`:** inspect script shebangs (e.g., `#!/bin/bash`, `#!/usr/bin/env python3`)
  and add the missing runtime package to `RDEPENDS:${PN}` or fix the shebang.
- **`ldflags` / `already-stripped` / `buildpaths`:** ensure the build system
  honors `${LDFLAGS}`, `${CFLAGS}`, `${DEBUG_PREFIX_MAP}`, and does not strip
  binaries during `make install`.
- **`32bit-time`:** ensure legacy 32-bit glibc recipes build with
  `-D_FILE_OFFSET_BITS=64 -D_TIME_BITS=64` (see `linux-app-dev`).
- **`patch-status` / `license`:** add valid `Upstream-Status:` headers and fix
  `LICENSE` / `LIC_FILES_CHKSUM` rather than suppressing QA.

## 7. Image Construction Failures (`do_rootfs` / `do_image_*`)
- Check `IMAGE_INSTALL`, `IMAGE_FEATURES`, packagegroups, `INCOMPATIBLE_LICENSE`,
  conflicting `RCONFLICTS` / file ownership collisions, `WKS_FILE` / partition
  size limits (`IMAGE_ROOTFS_SIZE` / `IMAGE_OVERHEAD_FACTOR`), and failing
  `pkg_postinst` scripts (`log.do_rootfs`).
- Use `oe-pkgdata-util` and `bitbake -g <image>` (see `yocto-rootfs-dev`) to
  verify which recipe provides each colliding or missing package.
