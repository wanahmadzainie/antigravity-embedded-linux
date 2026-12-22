---
name: target-hw-validation
description: >-
  Use this skill when building or executing on-target hardware validation,
  Hardware-in-the-Loop (HIL) test automation (Labgrid, pytest, LAVA),
  peripheral functional verification, reboot/power-cycle soak tests, or
  release sign-off test suites on embedded Linux devices.
---

# Target Hardware Validation & HIL Automation

Systematically verify hardware, kernel, root filesystem, and application
integration on physical target boards before release sign-off.

## 1. Execution & Safety Discipline
1. **Serialize Target Access:** Only one operator or verifier agent may flash,
   SSH into, toggle power/GPIOs on, or reboot a physical board at a time.
2. **Capture Exact Provenance:** Record board revision, serial number,
   bootloader version, `uname -a`, `/etc/os-release` / build ID, and DTB
   compatible string at the start of every test run.
3. **Non-Destructive & Clean Teardown:** Save and restore hardware state (LED
   triggers, GPIO directions, network routes, temporary test files) via cleanup
   traps so failed tests do not leave the target broken.

## 2. Layered Validation Strategy
1. **Boot & System Health Smoke Check:**
   - Verify zero unexpected errors in `dmesg -l emerg,alert,crit,err,warn` (or
     `journalctl -k -p warning -b`; note BusyBox `dmesg` lacks `-l`).
   - Confirm `systemctl is-system-running` reports `running`, `systemctl --failed`
     is empty, `/sys/kernel/debug/devices_deferred` is empty (when `debugfs` is
     enabled), and `coredumpctl list` (or crash logs) shows zero crashes.
2. **Peripheral Functional Suite:**
   - **Storage:** Sequential/random I/O and data integrity (`fio` or
     checksummed write/sync/read tests) without wearing raw flash excessively.
   - **Networking:** `ethtool` link speed/duplex/error counters, `ping`, and
     sustained throughput (`iperf3`) with zero RX/TX drops or CRC errors.
   - **Buses & I/O:** Serial/RS232/RS485 loopback, SocketCAN (`cansend`/
     `candump`), I2C/SPI sysfs driver bindings & sensor reads (use read-only
     `i2cdetect -y -r` only on known-safe buses — default Quick Write can
     corrupt EEPROMs or lock sensitive peripherals), GPIO (`libgpiod`), LEDs,
     RTC persistence across power cycle, USB host/gadget, thermal sensors.
   - **Watchdog:** Verify keepalive servicing and forced timeout reset recovery.
3. **Standard Kernel & OS Regression Suites (`kselftest`, `LTP`, `ptest`):**
   - Run upstream Linux **`kselftest`** (`tools/testing/selftests/`) for touched
     subsystems (GPIO, RTC, watchdog, net, timers, seccomp) and **LTP** (Linux
     Test Project) for syscall/POSIX/stress regression coverage.
   - On Yocto test images, run package-level **`ptest-runner`** to validate
     userspace libraries and system services on real target hardware.
4. **Endurance & Soak Testing:**
   - Run automated cold/warm reboot loops (e.g., 50–100+ cycles via PDU/relay
     or `reboot`) checking that all critical services and interfaces come up
     identically on every boot.
   - Run sustained combined CPU/memory/I/O/network load (`stress-ng` + `iperf3`)
     while monitoring memory leaks (`/proc/meminfo`, `slabtop`), thermal
     throttling, and application health.

## 3. HIL Automation Best Practices
- Prefer reproducible Python/pytest harnesses (e.g., **Labgrid** or **LAVA**)
  controlling serial console, network power switch (PDU), and SSH/fastboot/TFTP.
- Emit machine-readable results (JUnit XML / JSON) alongside raw `dmesg` and
  `journalctl -b` artifacts for regression comparison across builds.

```bash
# Baseline provenance & boot health smoke check on target
uname -a && cat /etc/os-release
if [ -r /proc/device-tree/compatible ]; then tr '\0' '\n' < /proc/device-tree/compatible; \
elif [ -d /sys/class/dmi/id ]; then head -n 1 /sys/class/dmi/id/board_vendor /sys/class/dmi/id/board_name /sys/class/dmi/id/bios_version 2>/dev/null; fi
dmesg -l emerg,alert,crit,err,warn
systemctl is-system-running || true
systemctl --failed --no-pager
if [ -r /sys/kernel/debug/devices_deferred ]; then cat /sys/kernel/debug/devices_deferred; \
else echo "Note: debugfs unavailable (devices_deferred not readable)"; fi
```

See [references/validation-matrix.md](./references/validation-matrix.md) for a
structured release test matrix.
