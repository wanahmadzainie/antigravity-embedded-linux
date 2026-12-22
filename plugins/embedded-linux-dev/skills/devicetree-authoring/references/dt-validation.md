# Device Tree Validation & Debugging Reference

## Useful Host Checks
- Compile a single DTB with extra warnings (`ARCH` e.g. `arm`, `arm64`, `riscv`):
  `make ARCH=<arch> CROSS_COMPILE=<prefix> W=1 <vendor>/<board>.dtb`
- Decompile a compiled `.dtb` to verify preprocessed macro expansion and
  override resolution:
  `dtc -I dtb -O dts -o /tmp/expanded.dts arch/<arch>/boot/dts/<vendor>/<board>.dtb`
- Compile a base DTB with symbols (`-@`, emitting `__symbols__`) and an overlay
  (`.dtso` -> `.dtbo`), then test-merge on host:
  `make ARCH=<arch> CROSS_COMPILE=<prefix> DTC_FLAGS=-@ <vendor>/<board>.dtb <vendor>/<overlay>.dtbo`
  `dtc -@ -I dts -O dtb -o overlay.dtbo overlay.dtso && fdtoverlay -i base.dtb -o merged.dtb overlay.dtbo`
- Check YAML schema tooling is current (`dtschema` / `dt-validate`):
  `dt-validate --version`

## Common `dtbs_check` / Runtime Pitfalls
- **Wrong `compatible` order:** Most-specific board/device string MUST come
  first, followed by fallback generic string.
- **Missing `#address-cells` / `#size-cells`:** Required on every bus node with
  addressed children; omit on non-addressed child containers unless binding
  requires them.
- **Active-low polarity mismatch:** Verify whether the schematic pin is active
  low (`RESET#`, `EN#`) and set `GPIO_ACTIVE_LOW` consistently with the driver
  (`gpiod_set_value` uses logical assertion, not electrical level).
- **RGMII PHY delays:** Avoid double-delaying (both MAC and PHY adding 2 ns
  skew); pick the exact `phy-mode` (`rgmii-id`, `rgmii-rxid`, `rgmii-txid`, or
  `rgmii`) required by PCB trace routing and PHY strapping.
- **Pinmux conflicts:** Check `/sys/kernel/debug/pinctrl/*/pinmux-pins` on
  target to ensure no two drivers claim the same pad.
