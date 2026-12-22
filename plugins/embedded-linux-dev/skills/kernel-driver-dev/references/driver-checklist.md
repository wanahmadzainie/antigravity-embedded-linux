# Kernel Driver Review & Teardown Checklist

## Probe & Lifecycle Safety
- [ ] All resource acquisitions handle `-EPROBE_DEFER` via `dev_err_probe()`
- [ ] `platform_set_drvdata()` / `i2c_set_clientdata()` set before registering
      IRQs or userspace interfaces
- [ ] IRQ requested only after hardware registers are initialized and private
      state is ready
- [ ] Device teardown disables hardware interrupts / cancels timers & workqueues
      (`cancel_work_sync`, `timer_delete_sync` / `timer_shutdown_sync`) before
      freeing memory
- [ ] `devm_mutex_init()` return value checked; `<linux/cleanup.h>` (`guard()`,
      `scoped_guard()`, `__free()`) never mixed with `goto` and uses
      `no_free_ptr()` / `return_ptr()` when transferring ownership
- [ ] `devm_add_action_or_reset()` used for custom cleanup so reverse-order
      unwind matches probe order
- [ ] Modern driver signatures used (`void (*remove)(struct platform_device *)`,
      single-arg `i2c_driver.probe()`)

## Memory, Timing & Types
- [ ] `time64_t` / `ktime_t` / `jiffies` helpers (`time_after`, `msecs_to_jiffies`)
      used for all timeouts (no raw `HZ` assumptions or 32-bit `time_t`)
- [ ] `readl_poll_timeout` / `regmap_read_poll_timeout` used instead of unbounded
      busy loops
- [ ] DMA buffers never allocated on the stack (`kmalloc` / `dma_alloc_coherent`,
      `ARCH_DMA_MINALIGN` cacheline-isolated), `dma_mapping_error()` checked,
      streaming sync (`dma_sync_single_for_*`) and `dma_wmb()`/`dma_rmb()` used
- [ ] All `copy_from_user` / `copy_to_user` return values checked, userspace
      sizes/indices bounds-checked against overflow, and struct padding zeroed
      before copying to userspace

## Static & Runtime Checks
- [ ] `make ARCH=<arch> CROSS_COMPILE=<prefix> W=1 C=2 <subdir>/` (or `M=<ext-dir>`
      for out-of-tree modules) passes cleanly
- [ ] Tested with `CONFIG_PROVE_LOCKING=y`, `CONFIG_DEBUG_ATOMIC_SLEEP=y`, and
      `CONFIG_DEBUG_LIST=y` where feasible
- [ ] Repeated driver `unbind` -> `bind` succeeds without warnings or leaked IRQs
