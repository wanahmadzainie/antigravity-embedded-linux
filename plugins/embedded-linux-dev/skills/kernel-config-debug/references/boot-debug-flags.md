# Kernel Boot & Runtime Debug Reference

## High-Value Kernel Command-Line Flags

| Flag | Purpose |
| :--- | :--- |
| `earlycon` | Early serial output before platform serial driver probes |
| `ignore_loglevel` | Print all `KERN_*` messages to console |
| `initcall_debug` | Log entry/exit and duration of every initcall (isolates boot hangs) |
| `clk_ignore_unused` | Temporary debug flag to detect missing DT clock phandles |
| `regulator_ignore_unused` | Temporary debug flag (Linux 6.8+) to isolate missing DT regulator consumers |
| `pd_ignore_unused` | Temporary debug flag to detect missing power-domain wiring |
| `dyndbg="file <path> +p"` | Enable built-in `dev_dbg`/`pr_debug` from boot (`<module>.dyndbg=+p` for loadable `.ko` modules; requires `CONFIG_DYNAMIC_DEBUG=y`) |

## Essential Target `debugfs` / `sysfs` Inspections

| What to Inspect | Command |
| :--- | :--- |
| Stuck deferred probes | `cat /sys/kernel/debug/devices_deferred` |
| Clock tree & enable counts | `cat /sys/kernel/debug/clk/clk_summary` |
| Regulator voltages & consumers | `cat /sys/kernel/debug/regulator/regulator_summary` |
| Pinmux assignments | `cat /sys/kernel/debug/pinctrl/*/pinmux-pins` |
| GPIO ownership & direction | `cat /sys/kernel/debug/gpio` (or `gpioinfo`) |
| Interrupt counts per CPU | `cat /proc/interrupts` |
| Running kernel config | `zcat /proc/config.gz` (requires `CONFIG_IKCONFIG_PROC=y`) |

## Latency & Performance Quick Checks

| Metric / Activity | Command |
| :--- | :--- |
| CPU hotspots & counters | `perf top` / `perf stat` |
| Scheduling & IRQ trace | `trace-cmd record -e sched -e irq` |
| Scheduling / timer latency | `rtla timerlat top` or `cyclictest -m -S -p 80 -i 1000 -D 60s` (`-m` locks memory) |
| Threaded IRQ priorities | `ps -eo pid,cls,rtprio,comm \| grep irq/` |
