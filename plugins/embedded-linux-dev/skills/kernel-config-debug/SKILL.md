---
name: kernel-config-debug
description: >-
  Use this skill when managing Linux kernel defconfigs or config fragments,
  diagnosing early boot hangs, kernel oopses/panics, locking/latency/memory
  issues, or running git bisect on kernel regressions.
---

# Linux Kernel Configuration & Debugging

## Managing Kernel Configurations Cleanly
1. **Minimize Diffs:** Always regenerate base configs with
   `make ARCH=<arch> savedefconfig` rather than hand-editing full `.config`
   files.
2. **Use Layered Config Fragments & Preemption Models:** Keep board,
   preemption/scheduler (`CONFIG_PREEMPT_NONE` / `PREEMPT_VOLUNTARY` /
   `PREEMPT` / `PREEMPT_RT` matched to throughput vs. latency requirements),
   security, and debug options in focused `.cfg` fragments and merge
   deterministically:
   ```bash
   # Omit -m so merge_config.sh runs alldefconfig (or allnoconfig with -n) and flags unapplied/dropped symbols
   ARCH=<arch> CROSS_COMPILE=<prefix> scripts/kconfig/merge_config.sh .config board.cfg debug.cfg
   # (Add -O <builddir> for out-of-tree builds and -r to flag redundant options)
   ```
3. **Verify Final Effective Options:** Never assume a fragment option stuck;
   verify in `.config` (missing `depends on` symbols silently drop options).
4. **Separate Production Hardening from Debug Fragments:** Keep security
   hardening options (`CONFIG_STRICT_KERNEL_RWX`, `CONFIG_STACKPROTECTOR_STRONG`,
   `CONFIG_HARDENED_USERCOPY`, `CONFIG_FORTIFY_SOURCE`, `CONFIG_DEVMEM=n` — or
   `CONFIG_STRICT_DEVMEM=y` + `CONFIG_IO_STRICT_DEVMEM=y` if `/dev/mem` is
   unavoidable) in release fragments, and isolate invasive debug options
   (`CONFIG_KASAN`, `CONFIG_PROVE_LOCKING`, `CONFIG_DEVMEM=y`,
   `CONFIG_MAGIC_SYSRQ`) in non-production `debug.cfg` fragments only.

## Early Boot & Runtime Debugging Workflow
1. **Silent Boot / Early Hang:**
   - Enable `CONFIG_SERIAL_EARLYCON` (or legacy `CONFIG_EARLY_PRINTK` on
     architectures that require it) and pass
     `earlycon ignore_loglevel initcall_debug` on the kernel command line.
   - If hang occurs after console switch, check clock gating
     (`clk_ignore_unused`) or regulator shutdown (`regulator_ignore_unused`) to
     isolate missing DT consumers.
2. **Driver & Subsystem Tracing:**
   - Use Dynamic Debug (`CONFIG_DYNAMIC_DEBUG`) for targeted `dev_dbg` logs:
     `echo 'file drivers/<subsystem>/<driver>/* +p' > /sys/kernel/debug/dynamic_debug/control`
   - Use `ftrace` (`function_graph`, `irqsoff`, `preemptoff`), `trace-cmd`, or
     `perf` for timing, wakeup, and latency analysis.
3. **Oops / Panic Decoding:**
   - Decode symbolic line numbers from raw stack traces against the matching
     unstripped `vmlinux` built with `CONFIG_DEBUG_INFO_DWARF_TOOLCHAIN_DEFAULT=y`
     (which selects promptless `CONFIG_DEBUG_INFO=y`; pass `CROSS_COMPILE=<prefix>`
     or `LLVM=1`, plus optional `[base_path|auto [modules_path]]` for loadable
     `.ko` modules):
     `CROSS_COMPILE=<prefix> scripts/decode_stacktrace.sh vmlinux [base_path|auto [modules_path]] < oops.log`
4. **Locking, Memory & Unit Testing:**
   - Enable `CONFIG_PROVE_LOCKING`, `CONFIG_DEBUG_ATOMIC_SLEEP`, `CONFIG_UBSAN`,
     `CONFIG_KASAN`, `CONFIG_DEBUG_KMEMLEAK`, or low-overhead `CONFIG_KFENCE`
     in a separate `debug.cfg` fragment (never ship heavy debug fragments in
     production builds).
   - Use KUnit (`./tools/testing/kunit/kunit.py run`) to test pure kernel and
     driver helper logic rapidly without booting target hardware.
5. **Regression Isolation:**
   - Use `git bisect start <bad> <good>` with a focused build/boot check to find
     the exact regressing commit.

See [references/boot-debug-flags.md](./references/boot-debug-flags.md) for
common kernel command-line and `debugfs` diagnostic commands.
