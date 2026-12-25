# antigravity-embedded-linux

A generic, multi-architecture (`arm`, `arm64`, `riscv`, `x86_64`) global [Google Antigravity](https://antigravity.google) (`agy`) plugin bundling **rules** and **skills** for **end-to-end embedded Linux engineering** — from initial board bring-up to production applications:

* **Board bring-up & bootloaders** (schematics/datasheets -> BootROM/SPL/TF-A/OpenSBI/U-Boot/UEFI, `OF_UPSTREAM`, `bootph-*`, `bootstd`, FIT signing -> Linux prompt)
* **Linux kernel & drivers** (standard & real-time kernels, Device Tree & YAML bindings, `dts-coding-style.rst`, modern `devm_*` + `<linux/cleanup.h>` drivers, `KUnit`, config/debugging, upstream-grade patch review)
* **Yocto Project build system, recipes, BSP, rootfs & debugging** (`bitbake-setup`/`kas`, official-doc-first & release-aware workflows, BitBake metadata/recipe maintenance, OE Style Guide & `oelint-adv`, layer separation, sstate/hashserv, `multiconfig`, `meta-<bsp>`, `UNPACKDIR`, minimal rootfs & package-inclusion analysis, `devtool`, SDK/eSDK, SPDX 3.0/VEX/CVE, build/QA/sstate triage)
* **Security, OTA, deployment & validation** (verified boot, `dm-verity`, MAC/SELinux/AppArmor, `auditd`, CIS/IEC 62443, atomic A/B OTA updates & rollback, reproducible flashing/provisioning/CI-CD releases, `kselftest`/`LTP`/`ptest` & HIL/soak validation)
* **Userspace libraries, applications & automation** (cross-compiled Linux C/C++ apps & shared/static libraries, `SONAME`/ABI/`pkg-config`, `clang-format`/`clang-tidy`, IPC/`systemd`/Yocto packaging, hardened Bash/POSIX scripting with `shellcheck`/`shfmt`)
* **Multi-agent `agy` orchestration** (`/swarm`, `/teamwork`, `run_workflow`, Git worktrees, BitBake & HIL board serialization)

---

## Repository Layout

```text
antigravity-embedded-linux/
├── README.md
├── LICENSE
├── .github/workflows/validate.yml
├── hooks/
│   └── commit-msg
├── scripts/
│   ├── check-commit-msg.py
│   └── install-global.sh
├── tests/
│   └── test_check_commit_msg.py
└── plugins/
    └── embedded-linux-dev/
        ├── plugin.json
        ├── assets/
        │   └── logo.svg
        ├── rules/
        │   └── AGENTS.md
        └── skills/
            ├── board-bringup/
            ├── bootloader-firmware/
            ├── devicetree-authoring/
            ├── kernel-driver-dev/
            ├── kernel-config-debug/
            ├── kernel-patch-review/
            ├── yocto-build-system/
            ├── yocto-recipe-metadata/
            ├── yocto-bsp-layer/
            ├── yocto-rootfs-dev/
            ├── yocto-build-debug/
            ├── embedded-linux-security/
            ├── ota-update-recovery/
            ├── embedded-deploy-release/
            ├── target-hw-validation/
            ├── linux-app-dev/
            ├── bash-shell-scripting/
            └── bsp-multi-agent/
```

---

## Included Skills

| Area | Skill | Purpose |
| :--- | :--- | :--- |
| **Bring-Up** | `board-bringup` | Phased hardware bring-up from schematics to validated Linux prompt |
| **Bootloader** | `bootloader-firmware` | U-Boot/SPL, TF-A, OpenSBI, UEFI, `OF_UPSTREAM`, `bootph-*`, `bootstd`, FIT signing |
| **Device Tree** | `devicetree-authoring` | `.dts`/`.dtsi`, overlays, YAML bindings, `dt_binding_check` & `CHECK_DTBS=y`/`dtbs_check` |
| **Drivers** | `kernel-driver-dev` | Modern kernel drivers (`devm_*`, `cleanup.h`, `regmap`, `dev_err_probe`, `KUnit`, PM, IRQ/DMA) |
| **Kernel Debug** | `kernel-config-debug` | `savedefconfig`, `.cfg` fragments, `earlycon`, `ftrace`, `KFENCE`/`KASAN`, `lockdep`, `git bisect` |
| **Kernel QA** | `kernel-patch-review` | `checkpatch.pl --strict --git`, `sparse`, `coccicheck`, `b4`, `git send-email`, DCO/trailers, parallel review |
| **Yocto Build** | `yocto-build-system` | Release-aware onboarding, official-doc priority, `bitbake-setup`/`kas`, CI cache keys, sstate/`BB_HASHSERVE`, `multiconfig`, SDK/eSDK, `runqemu` |
| **Yocto Recipes** | `yocto-recipe-metadata` | BitBake metadata (`.bb`/`.bbappend`/`.bbclass`/`.inc`/`.conf`), operators, `OVERRIDES`, fetchers, recipe create/update/audit, cross-distro checks |
| **Yocto BSP** | `yocto-bsp-layer` | `meta-<bsp>`, machine conf, `BBFILE_COLLECTIONS`, kernel/bootloader recipes, `UNPACKDIR`, `patchtest`/`Upstream-Status`, `wic`/flash |
| **Yocto Rootfs** | `yocto-rootfs-dev` | Minimal images, package-inclusion & what-if analysis, `PACKAGECONFIG`, `systemd` drop-ins, `devtool`, SPDX 3.0, VEX/`sbom-cve-check` & `CVE_STATUS` |
| **Yocto Debug** | `yocto-build-debug` | Introspection-first build/parse/fetch/patch/QA triage, log scanner, `bitbake-diffsigs`/`bitbake-dumpsig` sstate & performance debugging |
| **Security** | `embedded-linux-security` | Verified boot, `dm-verity`, kernel/OS hardening, MAC, `auditd`, CIS/IEC 62443 & CVE triage |
| **OTA Updates** | `ota-update-recovery` | A/B partitioning, RAUC/SWUpdate/Mender/OSTree, signed bundles, `bootcount` & `systemd` rollback |
| **Deploy & Release** | `embedded-deploy-release` | Flashing (`bmaptool`/`wic`/`TFTP`/`NFS`/`fastboot`/`DFU`/`MTD`), per-device provisioning, signed reproducible CI/CD releases |
| **Validation** | `target-hw-validation` | On-target & HIL automation (Labgrid/pytest/LAVA), `kselftest`/`LTP`/`ptest`, peripheral, reboot & soak tests |
| **Apps & Libs** | `linux-app-dev` | Modern C/C++ apps & shared/static libraries, ABI/`SONAME`/`pkg-config`, IPC, Y2038, hardening, Yocto packaging |
| **Shell Scripts** | `bash-shell-scripting` | Hardened Bash/POSIX scripting, `trap` hygiene, BusyBox `ash` portability, `shellcheck` |
| **Multi-Agent** | `bsp-multi-agent` | `/swarm`, `/teamwork`, `run_workflow`, `share` worktrees, single-BitBake/HIL rules |

---

## Global Installation

### Option 1 — Live Git-Linked Setup (Recommended)

Clone the repository and register its `plugins/` directory in `~/.gemini/config/plugins.json`:

```bash
git clone https://github.com/wanahmadzainie/antigravity-embedded-linux.git ~/antigravity-embedded-linux
~/antigravity-embedded-linux/scripts/install-global.sh
```

Preview without making changes, or remove the registration later:

```bash
~/antigravity-embedded-linux/scripts/install-global.sh --dry-run
~/antigravity-embedded-linux/scripts/install-global.sh --uninstall
```

Whenever you want updates across all projects:

```bash
git -C ~/antigravity-embedded-linux pull
```

### Option 2 — Snapshot Install via `agy` CLI

```bash
agy plugin validate --strict ~/antigravity-embedded-linux/plugins/embedded-linux-dev
agy plugin install ~/antigravity-embedded-linux/plugins/embedded-linux-dev
agy plugin list
```

### Toggle On / Off

```bash
agy plugin disable embedded-linux-dev
agy plugin enable embedded-linux-dev
```

---

## End-to-End Usage Examples (Board Bring-Up to Applications)

Once installed globally, `agy` automatically loads the baseline rules in `AGENTS.md` and activates the relevant skills based on your prompt. Launch `agy` with the repositories or documentation directories needed for your project:

```bash
agy --add-dir /path/to/linux \
    --add-dir /path/to/u-boot \
    --add-dir /path/to/meta-bsp \
    --add-dir /path/to/app-workspace \
    --add-dir /path/to/schematics
```

### 1. Board Bring-Up, Bootloader & Device Tree
*Skills activated: `board-bringup`, `bootloader-firmware`, `devicetree-authoring`*

> "Review `/path/to/schematics` and create a phased bring-up plan for our new `<arch>` board. Enable U-Boot with `CONFIG_OF_UPSTREAM` and `bootph-*` tags, draft the minimal board `.dts` and YAML binding for our custom sensor, and verify them with `make dt_binding_check` and `CHECK_DTBS=y`."

### 2. Linux Kernel Driver, Config Debugging & Patch Review
*Skills activated: `kernel-driver-dev`, `kernel-config-debug`, `kernel-patch-review`*

> "Implement a platform driver using `devm_*`, `regmap`, and `<linux/cleanup.h>` that is `PREEMPT_RT`-safe. Add a scoped `.cfg` fragment, build with `W=1 C=2`, run `checkpatch.pl --strict --git` and `KUnit`, and prepare a bisectable `b4` patch series for human review and DCO sign-off."

### 3. Yocto Recipes, BSP Layer, Rootfs Analysis, Build Debug & Atomic OTA
*Skills activated: `yocto-build-system`, `yocto-recipe-metadata`, `yocto-bsp-layer`, `yocto-rootfs-dev`, `yocto-build-debug`, `embedded-linux-security`, `ota-update-recovery`*

> "Add machine support in `meta-bsp` using `UNPACKDIR` conventions and verified FIT boot (`required = "conf"`), audit our custom recipes with `oelint-adv` and `yocto-check-layer`, trace why `libfoo` is pulled into the minimal `read-only-rootfs` + `dm-verity` image, triage any `do_package_qa` or sstate signature diffs, generate SPDX 3.0 + VEX/`CVE_STATUS`, and wire A/B OTA rollback with U-Boot `bootcount` and a finite `CONFIG_WATCHDOG_OPEN_TIMEOUT`."

### 4. Userspace C/C++ Libraries & Applications, Shell Tooling, HIL & Release
*Skills activated: `linux-app-dev`, `bash-shell-scripting`, `target-hw-validation`, `embedded-deploy-release`*

> "Create a cross-compiled C++ daemon and versioned shared library (`-fvisibility=hidden`, `SONAME`, `.pc`, Y2038-safe, least-privilege `systemd` unit) packaged in Yocto, write a `shellcheck`-clean flashing/diagnostic script, run serialized HIL checks (`dmesg`, `kselftest`, `ptest-runner`, reboot soak), and package signed `.wic`/`.wic.bmap` + SBOM release artifacts."

### 5. Multi-Agent Coordination
*Skill activated: `bsp-multi-agent`*

* **Plan & execute in parallel:** `/grill-me` -> `/plan` -> `/swarm` (read-only researchers on `inherit`, parallel authors editing disjoint files on `share` worktrees, and a single build/target verifier on `inherit`).
* **Multi-angle code or patchset review:** Ask `agy` to run a parallel `run_workflow` across correctness, concurrency, security, coding style, and upstream submission standards.
* **Autonomous build-fix-verify loop:** `/goal` with a single BitBake and physical-board owner to avoid concurrent build-tree or target-hardware races.

---

## Linux Kernel Commit Message Hook & Validator

Enforce Linux kernel commit rules (`<subsystem>: <summary>`, subject/body wrap limits with URL/log/commit-ref exemptions, contiguous trailers, `Fixes:` format, `Co-developed-by:`/`Signed-off-by:` pairing, and standard trailer casing) locally or in CI with zero third-party dependencies.

### One-Command Hook Setup

**Option A — Point Git to `hooks/` (recommended, tracks updates automatically):**

```bash
git config core.hooksPath hooks
```

*(From an external kernel/BSP repository, pass the absolute path: `git config core.hooksPath /path/to/antigravity-embedded-linux/hooks`.)*

**Option B — Symlink or copy into `.git/hooks/commit-msg`:**

```bash
# Symlink inside this repository (or use an absolute path from another repo)
ln -sf ../../hooks/commit-msg .git/hooks/commit-msg

# Or copy inside this repository:
cp hooks/commit-msg .git/hooks/commit-msg

# Or copy the standalone Python validator directly into any external repository:
cp /path/to/antigravity-embedded-linux/scripts/check-commit-msg.py .git/hooks/commit-msg
```

Set `COMMIT_MSG_STRICT=1` to fail on warnings (subject > 50 chars, body > 72 chars) and validate auto-generated `Merge`/`Revert`/`fixup!`/`squash!` commits.

### Validate a Commit Range (Pre-Merge / CI)

```bash
./scripts/check-commit-msg.py --git HEAD~5..HEAD
./scripts/check-commit-msg.py --strict --git origin/master..HEAD
```

---

## Validation

Validate the plugin manifest, rules, skill frontmatter, commit-msg hook, and helper scripts locally:

```bash
agy plugin validate --strict ./plugins/embedded-linux-dev
bash -n ./scripts/install-global.sh ./hooks/commit-msg
shellcheck -x ./scripts/install-global.sh ./hooks/commit-msg
python3 -B -m unittest discover -s tests -v
./scripts/check-commit-msg.py --git HEAD~2..HEAD
for s in plugins/embedded-linux-dev/skills/*/scripts/*.py; do python3 -B "${s}" --help >/dev/null; done
```

---

## Acknowledgments & Attribution

Selected Yocto Project / BitBake workflows, checklists, and helper scripts (`yocto-recipe-metadata`, `yocto-build-debug`, image-analysis and artifact-discovery helpers, and official-doc-first patterns) were adapted from [awesome-yocto-ai-agent-skills](https://github.com/prashantdivate/awesome-yocto-ai-agent-skills) (Copyright (c) 2026 Prashant Divate, licensed under the MIT License).

---

## License

MIT — see [LICENSE](./LICENSE).
