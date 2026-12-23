# Yocto Image Analysis Playbook ("Why Is It Included?" & "What-If")

## 1. Trace Why a Package Is in an Image
1. Confirm `MACHINE`, `DISTRO`, image recipe, package format (`rpm`/`ipk`/`deb`),
   and actual `TMPDIR` (`tmp*/deploy/images/<machine>/`).
2. Scan manifests, `pkgdata`, `buildhistory`, `.dot` graphs, and layer metadata
   with [../scripts/find_image_package_refs.py](../scripts/find_image_package_refs.py).
3. Map runtime package -> owning recipe and inspect its files:
   ```bash
   oe-pkgdata-util lookup-recipe <pkg>
   oe-pkgdata-util list-pkg-files <pkg>
   oe-pkgdata-util read-value RDEPENDS <pkg>
   oe-pkgdata-util read-value RRECOMMENDS <pkg>
   ```
4. Generate and search the dependency graph:
   ```bash
   bitbake -g <image>
   grep -E '"<pkg>"|-> "<pkg>"' task-depends.dot pn-buildlist 2>/dev/null || true
   ```
5. Check all possible inclusion sources — never assume direct `IMAGE_INSTALL`:
   - `IMAGE_INSTALL` / `CORE_IMAGE_EXTRA_INSTALL` / `IMAGE_FEATURES`
   - `packagegroup-*.bb` recipes and `MACHINE_EXTRA_RRECOMMENDS` / `DISTRO_EXTRA_RDEPENDS`
   - Transitive `RDEPENDS`, `RRECOMMENDS`, and automatic `shlibs` / `pkgconfig` deps

## 2. "What-If" Package Removal Impact Check
Before removing or pruning a package, verify:
- Is inclusion **direct** or **transitive** (which parent package pulls it in)?
- Does any `systemd` unit, script, kernel module, firmware loader, PAM/NSS
  module, OTA updater, or recovery flow depend on it at runtime?
- What is the cleanest lever?
  1. Remove from image recipe or `packagegroup-*.bb` (direct inclusion)
  2. Disable an optional dependency via `PACKAGECONFIG:remove` in a `.bbappend`
  3. Block an optional recommend via `BAD_RECOMMENDATIONS` (or
     `NO_RECOMMENDATIONS = "1"` cautiously)
  4. Split large optional binaries/assets into a separate subpackage in `PACKAGES`
- Never strip required compliance, update, rollback, or recovery utilities just
  to shrink image size.

## 3. Image Footprint Reduction Levers
- Exclude dev/debug/doc/static/test packages (`dbg-pkgs`, `dev-pkgs`, `doc-pkgs`,
  `staticdev-pkgs`, `ptest-pkgs`) from release images.
- Compare package and image size drift over time with `INHERIT += "buildhistory"`
  and `BUILDHISTORY_COMMIT = "1"`.
- Audit largest packages (`installed-package-sizes.txt`) and inspect individual
  files with `oe-pkgdata-util list-pkg-files <pkg>`.

## 4. Structured Reporting Format
When explaining package inclusion or removal impact, report:
1. **Owning recipe / provider** (distinguishing recipe name vs runtime package name)
2. **Direct source or transitive inclusion chain**
3. **Installed size** (from `buildhistory` or manifest/rootfs if available)
4. **Safe removal lever** — or explicit reason the package must stay
