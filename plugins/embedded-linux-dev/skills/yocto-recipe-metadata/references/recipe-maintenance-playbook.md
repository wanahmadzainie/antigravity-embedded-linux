# Yocto Recipe Maintenance Playbook

## 1. Create a New Recipe
1. **Check Existing Coverage First:**
   - Search local layers (`bitbake-layers show-recipes <name>`, `rg`) and the
     OpenEmbedded Layer Index (`https://layers.openembedded.org/`).
   - If a maintained layer already ships the package, add a scoped `.bbappend`
     instead of duplicating the recipe.
2. **Inspect Upstream Source:**
   - Identify build system (`autotools`, `cmake`, `meson`, `cargo`, `go-mod`,
     `python_setuptools_build_meta`, or custom `Makefile`).
   - Verify stable release tag/tarball checksums, license files, build-time
     dependencies, runtime dependencies, and optional features.
3. **Cross-Distro Reference Check (When Helpful):**
   - **OE-Core / `meta-openembedded`:** Yocto-native classes, splits, and QA patterns.
   - **Alpine `APKBUILD`:** Minimal embedded configure flags and small footprints.
   - **Buildroot package:** Cross-compile tweaks and dependency hints.
   - **Debian `rules`/`control`:** Upstreamable patches, `systemd` units, and
     runtime package splits.
4. **Author Clean Metadata:**
   - Scaffold with `recipetool create` when helpful, then clean up to match OE
     Style Guide ordering (`SUMMARY`, `HOMEPAGE`, `LICENSE`, `LIC_FILES_CHKSUM`,
     `DEPENDS`, `SRC_URI`, `SRCREV`/`sha256sum`, `S` per release, `inherit`,
     `PACKAGECONFIG`, tasks, `FILES`/`RDEPENDS`).
   - Disable generated docs/tests by default unless required by the product (or
     wire `inherit ptest` with a `run-ptest` script).

## 2. Update / Version-Bump a Recipe
1. Read the current `.bb`, any `.inc` files, and all `.bbappend` files across
   active layers (`bitbake-layers show-appends`).
2. Check the target stable upstream release (avoid pre-releases unless requested)
   and review release notes for ABI, dependency, configure flag, license, and
   security changes.
3. Update `PV` / filename, `SRCREV` or `SRC_URI[sha256sum]`, and verify
   `LIC_FILES_CHKSUM` **only after inspecting the changed license text**.
4. Re-evaluate every carried `.patch`:
   - Drop patches already merged upstream.
   - Refresh still-needed patches cleanly (`devtool upgrade` / `devtool modify`)
     and preserve valid `Upstream-Status:` headers (and `CVE:` tags where
     applicable).
5. Build the recipe (`bitbake <recipe>`), inspect `oe-pkgdata-util`, and test
   key reverse dependencies or the smallest affected image.

## 3. Audit a Recipe or `.bbappend`
Check systematically for:
- [ ] Missing `DEPENDS` (or host-tool leaks that should be `foo-native`)
- [ ] Missing or redundant `RDEPENDS:${PN}` (let automatic shlib/pkgconfig
      detection handle shared libraries; explicitly declare interpreted-script
      or runtime-plugin dependencies)
- [ ] Optional features hardcoded instead of exposed via `PACKAGECONFIG`
- [ ] Bundled third-party libraries that should link against system packages
- [ ] Stale version with unpatched CVEs or missing `Upstream-Status:` headers
- [ ] Incorrect `LICENSE`, unverified `LIC_FILES_CHKSUM`, or unsplit license
      exceptions
- [ ] `installed-vs-shipped` risk, bad `PACKAGES` ordering, or hardcoded host
      paths (`/usr/include`, `/usr/lib`, `/usr/local`)
- [ ] Overly broad `.bbappend` (e.g., wildcard `%` silently altering unintended
      versions or clobbering upstream `SRC_URI`/`EXTRA_OECONF`)
- [ ] Passes `oelint-adv` with zero unjustified `INSANE_SKIP` entries

## 4. Yocto Dependency Rules
- **Build-time libraries & tools:** `DEPENDS` (use `<tool>-native` for host
  build generators such as `pkgconfig-native`, `bison-native`, `protobuf-native`).
- **Runtime-only dependencies:** `RDEPENDS:${PN}` only when automatic shlib/
  interpreter detection cannot infer them (e.g., `dlopen()` plugins, helper
  binaries invoked via `exec`, config/data packages).
- **Optional features:** Expose via `PACKAGECONFIG[feat] = "--enable-feat,--disable-feat,build-dep,rdep"`.
- **Never** install missing host packages globally to hide a recipe dependency
  bug.

## 5. Structured Audit Report Format
When reporting recipe audit findings, lead with **Errors**, then **Warnings**,
then **Suggestions**. For each finding include:
1. **What is wrong** (specific variable, task, or QA issue)
2. **Why it matters** (reproducibility, ABI, security, license, or image impact)
3. **Where it appears** (file path and line)
4. **Suggested metadata change** (minimal, release-accurate fix)
