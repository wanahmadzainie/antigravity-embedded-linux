# Yocto Rootfs & BitBake Debugging Commands

## Package & Dependency Inspection
- Find which package provides a target file:
  `oe-pkgdata-util find-path /usr/bin/<tool>`
- List all files installed by a package:
  `oe-pkgdata-util list-pkg-files <pkg>`
- See why a package was pulled into an image (dependency graph):
  `bitbake -g <image>` -> inspect `pn-buildlist` and `task-depends.dot`
- Dump final evaluated value and override history of a variable:
  `bitbake-getvar -r <recipe> <VAR>` (or `bitbake -e <recipe> | grep -A 5 -B 5 '^<VAR>='`)

## Image Footprint & Build History
- Enable `INHERIT += "buildhistory"` and `BUILDHISTORY_COMMIT = "1"` to diff
  exact package additions, removals, and size changes between builds.
- Show largest installed packages from buildhistory (`<machine_arch>` converts
  hyphens in `MACHINE` to underscores, e.g., `qemux86_64`; `<tclibc>` is
  `glibc` or `musl`):
  `sort -k1 -nr buildhistory/images/<machine_arch>/<tclibc>/<image>/installed-package-sizes.txt | head -n 30`

## Clean Rebuild Targets
- Rebuild only compile/install after minor change:
  `bitbake -c compile -f <recipe> && bitbake <recipe>`
- Clean sstate for a single recipe without wiping the whole build:
  `bitbake -c cleansstate <recipe>`
