# Board Bring-Up Verification Checklist

## Stage 0 — Schematics & Datasheet Capture
- [ ] SoC part number, silicon revision, and errata reviewed
- [ ] Debug UART controller, TX/RX pins, logic level, and baud rate confirmed
- [ ] Boot strap pins and fallback boot order documented
- [ ] DRAM part, bus width, speed grade, and ECC/timing parameters captured
- [ ] All voltage rails (always-on vs. switched) and active polarities mapped
- [ ] Every I2C/SPI/MDIO device address, reset GPIO, and IRQ polarity listed

## Stage 1 — Bootloader (SPL / TF-A / OpenSBI / U-Boot / UEFI)
- [ ] BootROM / early firmware banner appears cleanly on debug UART
- [ ] DRAM size matches hardware and passes memory test
- [ ] Boot storage initializes (`mmc info`, `nvme scan`, `sf probe`, `nand info`)
- [ ] TFTP / Ethernet functional for rapid kernel/DTB iteration
- [ ] Bootloader passes valid DTB (`fdt addr` / `fdt print`) or ACPI tables

## Stage 2 — Minimal Linux Kernel
- [ ] `earlycon` prints early boot before main serial driver probes
- [ ] Console switches cleanly to platform TTY (`ttyS*`/`ttyAMA*`/`ttyLP*`/`ttyPS*`)
- [ ] CPU count, frequency, and memory (`free -m`) match hardware
- [ ] Rootfs mounts cleanly (initramfs / NFS / block / flash filesystem)
- [ ] `dmesg -l emerg,alert,crit,err` is clean for core subsystems

## Stage 3 — Peripheral Bring-Up Sign-Off
- [ ] `/sys/kernel/debug/devices_deferred` is empty
- [ ] Regulators and clocks match schematic nominal voltages/frequencies
- [ ] Storage read/write verified with checksums (`fio` / `dd` + `sha256sum`)
- [ ] Ethernet link up at expected speed/duplex; zero RX/TX CRC errors
- [ ] UART / RS485 / CAN / I2C / SPI devices probe and pass loopback or probe tests
- [ ] RTC holds time across power cycle
- [ ] Watchdog triggers reset when not pinged, keeps alive when serviced, and
      hands off cleanly from bootloader to Linux
- [ ] Clean `reboot` and `poweroff` verified across multiple cycles
- [ ] Bring-up debug flags (`initcall_debug`, `clk_ignore_unused`, open U-Boot
      prompt) removed before production release sign-off
