---
name: yocto-recipe-metadata
description: >-
  Use this skill when writing, updating, auditing, or inspecting BitBake
  metadata and Yocto Project recipes (.bb, .bbappend, .bbclass, .inc, .conf),
  variable operators, OVERRIDES, fetchers, tasks, PACKAGECONFIG, package splits,
  LICENSE/LIC_FILES_CHKSUM, or cross-distro packaging comparisons.
---

# BitBake Metadata & Yocto Recipe Maintenance

Author, update, and audit BitBake metadata cleanly using version-accurate syntax,
introspection-first verification, and minimal layer-local changes.

## 1. Release & Workspace Check (Before Editing)
1. **Verify Target Release & BitBake Version:**
   - Check `bitbake --version`, `conf/layer.conf` (`LAYERSERIES_COMPAT_<layer>`),
     `kas*.yml`/manifests, and release branch tags before applying syntax or
     `UNPACKDIR`/`S` conventions.
   - Never assume a variable, class, fetcher parameter, or override syntax is
     valid across every Yocto release.
2. **Search Existing Metadata First:**
   - Run `bitbake-layers show-recipes <name>`, search local `meta-*` layers, and
     check the OpenEmbedded Layer Index (`https://layers.openembedded.org/`)
     before authoring a new recipe.
   - Prefer a narrow `.bbappend` in the product layer over copying or modifying
     an upstream recipe in place.

## 2. BitBake Metadata Rules
1. **Operators & Overrides:**
   - Follow the OpenEmbedded Recipe Style Guide variable order (`SUMMARY` ->
     `LICENSE` -> `LIC_FILES_CHKSUM` -> `DEPENDS` -> `SRC_URI` -> `S` ->
     `inherit` -> tasks -> `FILES`/`RDEPENDS`).
   - Use modern colon overrides (`:append`, `:prepend`, `:remove`, `FILES:${PN}`,
     `RDEPENDS:${PN}`) on current releases (Kirkstone 4.0 LTS+), verifying legacy
     underscore syntax only on older branches.
   - Explain metadata edits in terms of **parse-time**, **task-time**,
     **packaging-time**, and **signature/sstate** impact. Never guess final
     values from recipe text alone — confirm via `bitbake-getvar` / `bitbake -e`.
2. **Release-Aware `UNPACKDIR` & `S`:**
   - **Scarthgap 5.0 LTS:** sources unpack under `${WORKDIR}` (e.g.,
     `S = "${WORKDIR}/git"`).
   - **Styhead 5.1 – Walnascar 5.2:** `S = "${WORKDIR}"` is disallowed; use
     `S = "${UNPACKDIR}/git"` or `S = "${UNPACKDIR}/${BP}"` (or
     `S = "${UNPACKDIR}"` for local-only files).
   - **Whinlatter 5.3+:** Git fetchers default `S` to `${UNPACKDIR}/${BP}` via
     `BB_GIT_DEFAULT_DESTSUFFIX` — omit redundant `S = ".../git"`.
   - Keep `LIC_FILES_CHKSUM` paths relative to `${S}` (reference `${UNPACKDIR}`
     only for auxiliary license files fetched outside `${S}`).

## 3. Recipe Maintenance Modes
1. **Create a Recipe:**
   - Inspect upstream build system, tags/tarballs, license files, dependencies,
     and optional features. When useful, compare OE-Core/`meta-openembedded`,
     Alpine `APKBUILD` (minimal embedded flags), Buildroot, and Debian packaging
     for configure flags, runtime splits, and patches.
   - Inherit the idiomatic build class (`autotools`, `cmake`, `meson`, `cargo`,
     `go-mod`, `python_setuptools_build_meta`, etc.), pin exact `SRCREV` (plus
     `branch=` and `protocol=https`) or `SRC_URI[sha256sum]`, and model host
     build tools as `foo-native` in `DEPENDS` (never rely on host installs).
2. **Update / Version-Bump a Recipe:**
   - Review upstream release notes for ABI, dependency, build-flag, license, and
     CVE changes before bumping `PV`/`SRCREV`/checksums.
   - Update `LIC_FILES_CHKSUM` only after inspecting the actual license diff;
     re-evaluate carried patches (drop upstreamed ones, refresh the rest with
     valid `Upstream-Status:` headers), and test reverse dependencies or the
     smallest affected image.
3. **Audit a Recipe or `.bbappend`:**
   - Check missing `DEPENDS`/`RDEPENDS`, unnecessary enabled features (move to
     `PACKAGECONFIG`), bundled libraries that should use system libs, host path
     contamination (`/usr/include`, `/usr/lib`), `FILES:${PN}` / `PACKAGES`
     split ordering (`installed-vs-shipped`), and overly broad `.bbappend` scope.
   - Never add `INSANE_SKIP`, `PREFERRED_PROVIDER`, `PREFERRED_VERSION`, or
     `BBMASK` globally without understanding blast radius and documenting why.

## 4. Verification & Introspection Commands
```bash
# Inspect providers, appends, tasks, and effective variable history
bitbake-layers show-recipes <recipe>
bitbake-layers show-appends
bitbake-getvar -r <recipe> SRC_URI
bitbake-getvar -r <recipe> DEPENDS
bitbake-getvar -r <recipe> PACKAGECONFIG
bitbake -e <recipe> | grep -E '^(OVERRIDES|FILES:|RDEPENDS:)'
bitbake -c listtasks <recipe>

# Lint recipe syntax/style and inspect resulting package splits
oelint-adv <path/to/recipe.bb>
bitbake <recipe>
oe-pkgdata-util list-pkg-files <pkg>
```

For build/parse/QA/sstate failures, use `yocto-build-debug`; for image inclusion
and footprint analysis, use `yocto-rootfs-dev`; for BSP layer compliance and
patch submission, use `yocto-bsp-layer`.

See [references/bitbake-metadata-cheatsheet.md](./references/bitbake-metadata-cheatsheet.md)
for BitBake operators, overrides, fetchers, and packaging variables, and
[references/recipe-maintenance-playbook.md](./references/recipe-maintenance-playbook.md)
for step-by-step recipe create/update/audit workflows.
