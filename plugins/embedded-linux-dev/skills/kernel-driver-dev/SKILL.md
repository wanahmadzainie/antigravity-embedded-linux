---
name: kernel-driver-dev
description: >-
  Use this skill when designing, writing, porting, refactoring, reviewing, or
  debugging any Linux kernel device driver (platform, PCIe, USB, I2C, SPI,
  UART/serial, GPIO, pinctrl, PWM, MDIO/net, IIO, hwmon, input, RTC, watchdog,
  char, block, DMA, or out-of-tree modules).
---

# Linux Kernel Device Driver Development

Write drivers using modern, upstream-aligned kernel idioms so discovery,
lifecycle teardown, concurrency, power management, and security work reliably
across architectures and kernel versions.

## 1. Target Tree & Subsystem Discovery (First Step)
Before writing code, verify the exact target kernel APIs in-tree rather than
relying on memory (kernel signatures evolve every release):
- Check the kernel version (`Makefile`), target `ARCH`, and relevant headers in
  `include/linux/` and `Documentation/driver-api/`.
- Read 1–2 recently maintained in-tree drivers in the same subsystem to match
  current probe/remove signatures, registration helpers, and DT/ACPI bindings.

## 2. Design & Implementation Guidelines
1. **Managed Resources (`devm_*`) & Scope-Based Cleanup (`<linux/cleanup.h>`):**
   - Prefer `devm_kzalloc`, `devm_platform_ioremap_resource`, `devm_clk_get_enabled`,
     `devm_gpiod_get_optional`, `devm_regulator_get_enable` / `devm_regulator_get`,
     `devm_mutex_init` (returns `int` — always check for `-ENOMEM`),
     `devm_request_threaded_irq`, and `devm_add_action_or_reset` to eliminate
     manual unwind leaks and teardown races.
   - Use `<linux/cleanup.h>` (`guard(mutex)`, `scoped_guard()`, `__free()`)
     when supported by the target kernel: never mix `goto` with cleanup
     variables in the same function, declare/initialize `__free()` variables at
     acquisition (reverse-order teardown), transfer ownership with
     `no_free_ptr()` / `return_ptr()`, and remember `scoped_guard()` expands to
     a `for` loop (`break`/`continue` exits the guard, not an outer loop).
   - Use current bus signatures (e.g., void `platform_driver.remove()`, single-arg
     `i2c_driver.probe(struct i2c_client *)`); never combine `devm_request_threaded_irq()`
     with a manual `remove()` that disables clocks/hardware before `devm_*`
     teardown runs (keep all teardown in `devm_add_action_or_reset()` order or
     explicitly free/disable IRQs first).
2. **Deferred Probe, Hardware Matching & Bus Access:**
   - Return `dev_err_probe(dev, err, "...")` in `probe()` for resource lookups
     (`clk`, `regulator`, `gpio`, `reset`, `irq`, `phy`) so `-EPROBE_DEFER` is
     silently tracked in `/sys/kernel/debug/devices_deferred`.
   - Match variants via `of_device_id`, `acpi_device_id`, `pci_device_id`, or
     `usb_device_id` with typed match data (`device_get_match_data()`), never
     `#ifdef` board hacks.
   - Prefer firmware-agnostic `device_property_*` / `fwnode` APIs and `regmap`
     (`devm_regmap_init_mmio`, `_i2c`, `_spi`) where register locking, caching,
     or bus abstraction helps.
3. **Concurrency, Locking, Timing & IRQs (Standard & Real-Time Kernels):**
   - Keep hard IRQ handlers minimal; use threaded IRQs, workqueues, or NAPI for
     sleeping bus I/O or heavy processing.
   - Maintain a `lockdep`-clean lock hierarchy across standard and `PREEMPT_RT`
     kernels: never sleep (`mutex_lock`, `GFP_KERNEL`, `msleep`) in
     atomic/spinlock contexts, avoid `raw_spinlock_t` unless strictly required,
     and never acquire regular `spinlock_t` inside `raw_spinlock_t` or
     `preempt_disable()` (on `PREEMPT_RT`, `spinlock_t`/`rwlock_t` become
     sleeping `rt_mutex`es and `spin_lock_irqsave()` does not mask HW IRQs; use
     `local_lock_t` instead of `preempt_disable()`/`get_cpu()` and `irq_work`
     to defer work from hard-IRQ/`raw_spinlock_t` contexts).
   - Use bounded polling (`readl_poll_timeout`, `regmap_read_poll_timeout`) and
     Y2038-safe time APIs (`ktime_t`, `time64_t`, `msecs_to_jiffies`).
4. **DMA, Power Management & Security:**
   - Set DMA masks explicitly (`dma_set_mask_and_coherent`), never DMA to/from
     stack buffers, isolate non-coherent DMA buffers on cacheline boundaries
     (`ARCH_DMA_MINALIGN`), always check `dma_mapping_error(dev, addr)`, pair
     `dma_map_*`/`dma_unmap_*` and `dma_sync_single_for_{cpu,device}()`, order
     descriptor ownership with `dma_wmb()`/`dma_rmb()` (note `*_relaxed()` I/O
     accessors omit ordering barriers), and use explicit endian types (`u8`,
     `u32`, `__le32`, `__be32`, `le32_to_cpu()`).
   - Use modern PM macros (`DEFINE_SIMPLE_DEV_PM_OPS`,
     `DEFINE_RUNTIME_DEV_PM_OPS` or `SYSTEM_SLEEP_PM_OPS` + `RUNTIME_PM_OPS`,
     `pm_sleep_ptr()`, `pm_ptr()`, `devm_pm_runtime_enable()`,
     `pm_runtime_resume_and_get()`) instead of `#ifdef CONFIG_PM_SLEEP`.
   - Validate all userspace/DMA inputs (`ioctl`, `sysfs`, descriptors), guard
     against integer overflows (`struct_size`, `array_size`,
     `check_mul_overflow`), and zero struct padding before `copy_to_user()`.
5. **Style, Build Wiring & Contribution Hygiene:**
   - Follow `Documentation/process/coding-style.rst`, wire `Kconfig` (`depends on`,
     `COMPILE_TEST`, minimal `select`) and `Makefile`, and declare
     `MODULE_DEVICE_TABLE`, `MODULE_LICENSE("GPL")` (paired with
     `// SPDX-License-Identifier: GPL-2.0-only` — never pass `"GPL-2.0-only"`
     to `MODULE_LICENSE()`, which taints the kernel), `MODULE_AUTHOR`, and
     `MODULE_DESCRIPTION`.
   - Follow `Documentation/process/coding-assistants.rst`: never auto-add
     `Signed-off-by:` tags, and explicitly state anything not built or tested.

## 3. Verification Steps
Build both built-in (`=y`) and modular (`=m`) where supported, run static
analysis and KUnit tests, and validate bind/unbind on target:

```bash
# Cross-build with extra warnings (W=1) and sparse on all files (C=2; C=1 checks only recompiled files)
make ARCH=<arch> CROSS_COMPILE=<prefix> W=1 C=2 <subdir>/
# (For out-of-tree modules: make -C <kbuild> M=$PWD W=1 C=2 modules)

# Style, spelling, Coccinelle, and unit tests
./scripts/checkpatch.pl --strict --codespell <files-or-patch>
make ARCH=<arch> coccicheck MODE=report M=<subdir>
./tools/testing/kunit/kunit.py run --kunitconfig=<subdir>

# On-target lifecycle check (verify zero leaks/warnings in dmesg)
echo <dev-name> > /sys/bus/<bus>/drivers/<drv>/unbind
echo <dev-name> > /sys/bus/<bus>/drivers/<drv>/bind
```

See [references/driver-checklist.md](./references/driver-checklist.md) for
teardown/locking pitfalls and
[references/subsystem-patterns.md](./references/subsystem-patterns.md) for a
subsystem API and kernel documentation lookup table.
