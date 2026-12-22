---
name: board-bringup
description: >-
  Use this skill when enabling a new embedded Linux board or SoC (ARM, ARM64,
  RISC-V, x86_64) from schematics and datasheets through BootROM,
  SPL/TF-A/OpenSBI/U-Boot/UEFI, minimal Linux kernel boot, peripheral bring-up,
  and soak validation.
---

# Embedded Linux Board Bring-Up

Follow a strict phased bring-up sequence so hardware, bootloader, Device Tree,
and driver issues are isolated one layer at a time.

## Phase 0 — Hardware Intake (Before Writing Code)
Extract and record every board-level hardware contract from schematics and SoC
datasheets:
1. **Power & Reset:** PMIC rails, voltage domains, enable GPIOs, power-good
   signals, reset polarity/timing, and watchdog wiring.
2. **Clocks:** Main crystal frequencies, RTC oscillator, Ethernet/USB reference
   clocks, and clock routing.
3. **Boot & Storage:** Boot-mode strap pins, UART console pins/baud rate,
   DRAM density/timings, and boot media (eMMC, SD, NVMe, QSPI/NOR, raw NAND).
4. **Bus Topology:** I2C/SPI bus addresses, MDIO PHY addresses and reset GPIOs,
   PCIe/USB VBUS switches, interrupt lines, and expansion buses.

See [references/bringup-checklist.md](./references/bringup-checklist.md) for
the full stage-by-stage verification checklist.

## Phase 1 — Bootloader & Minimal Hardware Alive
1. Bring up serial debug console first (BootROM -> SPL / TF-A / OpenSBI ->
   U-Boot / UEFI).
2. Verify DRAM initialization and memory test (`mtest` with explicit safe range
   outside U-Boot's relocated code/stack/malloc from `bdinfo`; requires
   `CONFIG_CMD_MEMTEST`).
3. Verify boot media read (eMMC/SD/NVMe/QSPI/NAND) and network boot (TFTP/DHCP)
   if available for fast iteration.
4. Confirm the bootloader passes the correct DTB (or ACPI tables), `bootargs`,
   MAC addresses, and memory nodes to the kernel.

## Phase 2 — Minimal Linux Boot to Prompt
1. Boot with minimal Device Tree (or ACPI/UEFI on `x86_64`) covering CPU,
   memory, timer, interrupt controller, debug UART, root storage, and
   `earlycon` enabled.
2. Confirm clean kernel decompression, console handoff, clock/regulator init,
   and root filesystem mount (initramfs, NFS, or flash/eMMC).
3. Eliminate all early `dmesg` errors and unhandled deferred probes before
   enabling secondary peripherals.

## Phase 3 — Incremental Peripheral Enablement
Enable peripherals in dependency order:
1. Regulators, clocks, pinctrl, GPIO, and I2C/SPI controllers.
2. Persistent storage (eMMC/SD/NAND/EEPROM) and RTC.
3. Networking (Ethernet PHY/RGMII delays, MDIO, link negotiation, ping/iperf).
4. Serial/UARTs (RS232/RS485/RTS/CTS), CAN, USB host/gadget, LEDs, ADC/PWM.
5. Watchdog, thermal sensors, SMP bring-up, and power/reboot paths (verify
   TF-A BL31 PSCI on `arm64` or OpenSBI `HSM`/`SRST` on `riscv`).

## Phase 4 — Validation, Security Gate & Hand-Off
1. Verify zero unexpected errors in `dmesg -l emerg,alert,crit,err,warn` (or
   `journalctl -k -p warning -b`).
2. Check `/sys/kernel/debug/devices_deferred` is empty (no stuck probes).
3. Run repeated cold/warm reboot cycles, verify gap-free bootloader-to-kernel
   watchdog handoff and reset recovery, and run interface stress tests.
4. Before production hand-off, lock down bring-up debug aids (remove `earlycon`/
   `initcall_debug`/`clk_ignore_unused`, disable interactive U-Boot bypass,
   verify hardware RNG/TPM and signed boot chain if required).
5. Capture pinmux, clock tree, regulator state, and interrupt baselines before
   integrating into the Yocto BSP layer.

```bash
dmesg -l emerg,alert,crit,err,warn
cat /sys/kernel/debug/devices_deferred
cat /sys/kernel/debug/clk/clk_summary
cat /sys/kernel/debug/regulator/regulator_summary
cat /proc/interrupts
```
