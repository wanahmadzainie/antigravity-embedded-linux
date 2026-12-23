# BitBake Metadata Cheatsheet

Verify version-sensitive details against the target workspace release and the
official BitBake manual (`https://docs.yoctoproject.org/bitbake/`).

## File Roles
- `.bb`: Recipe metadata for one buildable target.
- `.bbappend`: Layer-local extension matching a recipe basename/version pattern
  (use `%` wildcards intentionally to avoid silent drift or dangling appends).
- `.bbclass`: Reusable build/packaging behavior inherited via `inherit`.
- `.inc`: Shared metadata fragments pulled in via `require` (fatal if missing)
  or `include` (optional).
- `.conf`: Layer, machine, distro, multiconfig, or local configuration.

## Variable Assignment Operators
| Operator | Behavior |
| :--- | :--- |
| `=` | Standard deferred expansion assignment |
| `?=` | Soft default if currently unset at parse point (**first** `?=` wins) |
| `??=` | Weak default applied at end of parsing if still unset (**last** `??=` wins; `+=`/`=+`/`.=`/`=.` override rather than append to it) |
| `:=` | Immediate expansion at parse point |
| `+=` / `=+` | Append / prepend with a single separating space |
| `.=` / `=.` | Append / prepend without adding whitespace |
| `:append` / `:prepend` | Deferred override-style concat (no auto-space — include leading/trailing space explicitly!) |
| `:remove` | Deferred whitespace-delimited token removal applied after other ops |

Always confirm evaluated values and assignment history with
`bitbake-getvar -r <recipe> <VAR>` or `bitbake -e <recipe>`.

## Overrides (`OVERRIDES`)
- Common `OVERRIDES` contexts: `machine`, `distro`, `class-target`/
  `class-native`/`class-nativesdk`, architecture/tune (`arm`, `aarch64`,
  `riscv64`, `x86-64`), libc (`libc-glibc`, `libc-musl`), and task
  (`task-compile`).
- Package-scoped variables (`FILES:${PN}`, `RDEPENDS:${PN}`, `RRECOMMENDS:${PN}`)
  use package-name suffixes looked up per package during packaging rather than
  global `OVERRIDES` entries.
- Inspect `OVERRIDES` in `bitbake -e <recipe>` before assuming precedence;
  rightmost entries in `OVERRIDES` win.

## Task Execution & Signatures
- Common task flow: `fetch` -> `unpack` -> `patch` -> `configure` ->
  `compile` -> `install` -> (`populate_sysroot` in parallel with
  `package` -> `packagedata` -> `package_write_*`) -> `build`.
- Inspect tasks: `bitbake -c listtasks <recipe>`.
- Re-run one task during debugging: `bitbake -f -c <task> <recipe>`.
- Task metadata changes alter task hashes (`sstate`). Diagnose unexpected
  rebuilds with `bitbake-dumpsig` / `bitbake-diffsigs` (see `yocto-build-debug`).

## Fetchers & Release-Aware `S`
- Common `SRC_URI` schemes: `file://`, `git://`, `gitsm://`, `https://`,
  `crate://`, `gomod://`, `npm://`.
- Pin Git revisions explicitly (`branch=`, `protocol=https`, full 40-char
  `SRCREV`; never `${AUTOREV}` in release layers) and tarball downloads with
  `SRC_URI[sha256sum]`.

```bitbake
# Release-aware source directory convention:
# - Scarthgap 5.0 LTS:      S = "${WORKDIR}/git"
# - Styhead 5.1-Walnascar:  S = "${UNPACKDIR}/git"
# - Whinlatter 5.3+:        omit S (BB_GIT_DEFAULT_DESTSUFFIX unpacks to ${UNPACKDIR}/${BP}; S = "${WORKDIR}/..." is an error)
SRC_URI = "git://example.org/project.git;branch=main;protocol=https"
SRCREV = "0123456789abcdef0123456789abcdef01234567"
```

## Packaging & License Variables
- When files are missing from packages or fail `installed-vs-shipped`, inspect
  `${D}`, `PACKAGES` (first matching package claims each file), and
  `FILES:${PN}*`.
- Runtime dependency controls: `RDEPENDS:${PN}`, `RRECOMMENDS:${PN}`,
  `RPROVIDES:${PN}`, `RCONFLICTS:${PN}`, `RREPLACES:${PN}`.
- License metadata: use exact SPDX/OE identifiers in `LICENSE` (preserving
  multi-license expressions and exceptions) and verify upstream license files
  before setting or updating `LIC_FILES_CHKSUM`.
