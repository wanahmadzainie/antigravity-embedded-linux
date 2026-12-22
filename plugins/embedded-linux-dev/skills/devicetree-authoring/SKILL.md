---
name: devicetree-authoring
description: >-
  Use this skill when authoring, modifying, or validating Linux Device Tree
  sources (.dts, .dtsi, overlays) and YAML Device Tree bindings for embedded
  boards and peripherals.
---

# Linux Device Tree Authoring & Validation

Keep Device Tree descriptions strictly declarative (describing hardware, not OS
policy) and aligned with upstream YAML schema bindings.

## Authoring Rules
1. **Separate SoC from Board & SPDX Headers:** Keep SoC-level blocks in
   `<soc>.dtsi`, shared carrier/SOM hardware in `<som>.dtsi`, and board wiring
   in `<board>.dts`. Use upstream dual SPDX headers on new files:
   `// SPDX-License-Identifier: (GPL-2.0-only OR BSD-2-Clause)` in `.dts`/`.dtsi`
   and `# SPDX-License-Identifier: (GPL-2.0-only OR BSD-2-Clause)` in YAML
   bindings (parentheses required by `dt-doc-validate`).
2. **Use Binding Headers:** Always include `dt-bindings/*` macros for GPIO
   flags (`GPIO_ACTIVE_LOW`), IRQ triggers (`IRQ_TYPE_EDGE_FALLING`), pinctrl,
   clocks, and resets — avoid raw magic integers.
3. **Node Naming, Ordering & Coding Style (`dts-coding-style.rst`):**
   - Follow `Documentation/devicetree/bindings/dts-coding-style.rst`: use tabs
     in `.dts`/`.dtsi` (2-space indent in YAML bindings), order properties
     (`device_type`, `compatible`, `reg`, `ranges`, standard properties, vendor
     properties, blank line + `status` last), separate child nodes with blank
     lines, sort addressed child nodes by ascending `@<unit-address>`, and sort
     unaddressed subnodes alphabetically.
   - Use generic node names (`serial@...`, `ethernet@...`, `led-controller`,
     `gpio-keys`) per the Devicetree Specification.
   - Match `@<unit-address>` strictly to the first `reg` entry without leading
     zeros (`@1000`, not `@0x00001000`).
   - Keep `status = "disabled";` in `.dtsi` and enable explicitly with
     `status = "okay";` in the board `.dts`.
4. **Complete Hardware Wiring:** Wire explicit `pinctrl-0`/`pinctrl-names`,
   `clocks`/`clock-names`, `resets`, `*-supply` regulators, and `interrupts` /
   `interrupt-parent` directly against the schematic.
5. **Reserved Memory & DMA:** Place fixed carveouts (`no-map`, `reusable`, CMA)
   under `/reserved-memory` with accurate `#address-cells`/`#size-cells`, and
   define `dma-ranges` / `iommus` where bus address translation applies.
6. **YAML Binding Schema Standards:** For new or updated bindings under
   `Documentation/devicetree/bindings/`, include `$id`, `$schema`, `maintainers`,
   complete `properties` + `required`, `additionalProperties: false` (or
   `unevaluatedProperties: false` when referencing common schemas via `$ref`),
   and a minimal valid `examples:` block.

## Verification Steps
Run schema and compiler checks from the kernel tree before testing on target:

```bash
# 1. Compile DTBs cleanly with W=1 warnings enabled
make ARCH=<arch> CROSS_COMPILE=<prefix> W=1 dtbs

# 2. Validate custom/modified YAML bindings (when touching bindings)
make ARCH=<arch> dt_binding_check DT_SCHEMA_FILES=<path/to/binding.yaml>

# 3. Validate target board DTB against all schemas (or pass DT_SCHEMA_FILES=... to scope)
make ARCH=<arch> CROSS_COMPILE=<prefix> W=1 CHECK_DTBS=y <vendor>/<board>.dtb
make ARCH=<arch> CROSS_COMPILE=<prefix> CHECK_DTBS=y DT_SCHEMA_FILES=<path/to/binding.yaml> <vendor>/<board>.dtb
# (Use `make ARCH=<arch> dtbs_check` for full-architecture schema sweeps)
```

On the running target, inspect the live flattened tree:

```bash
dtc -I fs -O dts /proc/device-tree 2>/dev/null | less
cat /sys/kernel/debug/pinctrl/*/pinmux-pins
```

See [references/dt-validation.md](./references/dt-validation.md) for common
`dtbs_check` pitfalls and overlay validation commands.
