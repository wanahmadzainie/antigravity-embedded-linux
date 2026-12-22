# Target Hardware & Release Validation Matrix

| Category | Verification Check | Pass Criteria |
| :--- | :--- | :--- |
| **Boot Health** | `dmesg -l emerg,alert,crit,err,warn` (or `journalctl -k -p warning -b`), `devices_deferred` | Zero unexpected kernel errors; no stuck deferred probes |
| **System Services** | `systemctl is-system-running`, `systemctl --failed` | `running` (not `degraded`); zero failed units |
| **Storage** | Checksummed read/write + `fsck` / mount options | Zero data corruption; expected `ro`/`nodev`/`nosuid` flags |
| **Networking** | `ethtool -S`, `iperf3`, firewall check | Link speed/duplex match; zero CRC/drop spikes; only expected ports open |
| **Serial / Buses** | Loopback (UART/CAN), I2C/SPI sysfs/IIO checks (`i2cdetect -y -r` on safe buses), `gpioinfo` | All peripherals probe cleanly and pass data integrity test |
| **RTC & Time** | `hwclock -r` across power-off + NTP/chrony sync | Time retained across power cycle; clock sync converges |
| **Watchdog** | Service ping + forced timeout test | Stays alive while pinged; resets cleanly within timeout |
| **Applications** | Daemon health, IPC, memory stability, `coredumpctl` | Zero crashes/OOMs; stable RSS/FD counts under load |
| **Soak / Reboot** | Automated reboot loop + `stress-ng` + thermal check | 100% clean boots; no leaks, lockups, or thermal runaway |
