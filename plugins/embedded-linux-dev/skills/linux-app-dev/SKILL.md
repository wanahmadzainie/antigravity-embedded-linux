---
name: linux-app-dev
description: >-
  Use this skill when writing, porting, cross-compiling, hardening, debugging,
  or packaging Linux userspace C/C++ applications and shared/static libraries
  for embedded hardware.
---

# Embedded Linux Userspace Applications & Libraries (C/C++)

Build reliable, hardened, Y2038-safe Linux C/C++ applications and shared/static
libraries that cross-compile cleanly and integrate smoothly with `systemd` and
Yocto Project recipes.

## System Programming & Portability
1. **Standard Linux Interfaces:**
   - Use canonical kernel userspace APIs: `libgpiod` (v2 where available, never
     deprecated `/sys/class/gpio`), `termios` (`TIOCSRS485` for RS485),
     `i2c-dev`, `spidev`, `SocketCAN`, `netlink`, and `watchdog` `ioctl`s.
   - Prefer event-driven multiplexing (`epoll`/`poll` with `timerfd`,
     `signalfd`, `eventfd`) over busy polling or unsafe signal handlers.
2. **Language, 32-Bit & 64-Bit Target Portability:**
   - Use modern C (C11/C17/C23) or modern C++ (C++17/C++20/C++23 with RAII,
     smart pointers, and `std::span`; evaluate `-fno-exceptions`/`-fno-rtti`
     only where footprint/determinism require it).
   - On legacy 32-bit `glibc >= 2.34` targets (`arm`, `i386`, `mips32`,
     `powerpc32`), compile **distro-wide** with
     `-D_FILE_OFFSET_BITS=64 -D_TIME_BITS=64` for Y2038 safety (do not enable
     `_TIME_BITS=64` on a single binary linked against 32-bit-`time_t` sysroot
     libs, which causes silent ABI struct mismatches; expose fixed-width
     `int64_t` in public library headers). `aarch64`, `riscv64`, `x86_64`,
     `riscv32` glibc, and `musl >= 1.2` use 64-bit `time_t` natively.
3. **Error Handling & Resource Safety:**
   - Check every syscall/library return value; handle `EINTR` and partial
     `read()`/`write()` loops cleanly.
   - Use `CLOCK_MONOTONIC` for timeouts and intervals (`CLOCK_BOOTTIME` when
     timers must advance across suspend; never `CLOCK_REALTIME`, which jumps on
     NTP/chrony sync), and configure `pthread_condattr_setclock(&attr, CLOCK_MONOTONIC)`
     or `pthread_cond_clockwait()` since `pthread_cond_timedwait()` defaults to
     `CLOCK_REALTIME`.
4. **Concurrency & Scheduling (Standard & Deterministic Loops):**
   - Use `pthread` or C++ `std::thread` with strict lock ordering to avoid
     deadlocks and priority inversion (`PTHREAD_PRIO_INHERIT`).
   - Use default `SCHED_OTHER` for general services; for deterministic
     low-latency control loops (`SCHED_FIFO`/`SCHED_RR`), avoid heap allocation
     and page faults in hot paths (`mlockall(MCL_CURRENT | MCL_FUTURE)` and
     stack prefaulting where appropriate).

## Cross-Compilation & Hardening
1. **Toolchain & Build System:**
   - Respect `CC`, `CXX`, `AR`, `RANLIB`, `CFLAGS`, `CXXFLAGS`, `LDFLAGS`,
     `PKG_CONFIG_SYSROOT_DIR`, `PKG_CONFIG_LIBDIR` (unset `PKG_CONFIG_PATH` so
     host `/usr/lib/pkgconfig` cannot leak in), and `DESTDIR`, using clean
     `CMake` toolchain files or `Meson` cross files so builds work unchanged
     under standalone Yocto SDKs (`environment-setup-*`) and BitBake recipes.
2. **Compiler Warnings, Memory & Security Hardening:**
   - Build with `-Wall -Wextra -Wformat=2 -Wformat-security -Wshadow -Werror`
     (in CI/dev).
   - Enable hardening flags (when not already injected by Yocto; note `-O2` is
     required for `_FORTIFY_SOURCE`):
     - Common: `-O2 -fstack-protector-strong -U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=3`
       (GCC/Clang >= 12 + glibc >= 2.34; use `=2` on older glibc; `musl`
       requires `fortify-headers`), `-Wl,-z,relro,-z,now -Wl,-z,noexecstack`,
       plus `-D_GLIBCXX_ASSERTIONS` for C++/libstdc++ and
       `-fstack-clash-protection` where supported (omit on 32-bit `arm` GCC,
       where it warns/errors under `-Werror`).
     - Executables only: `-fPIE` (compile) + `-pie` (link). Shared libraries:
       `-fPIC` (compile) + `-shared` (link).
   - Guard allocations against integer overflow (`__builtin_mul_overflow` /
     `calloc`), erase secrets with `explicit_bzero()`, and enforce TLS 1.2+/1.3
     certificate + hostname verification for networked clients.
3. **Shared & Static Library Engineering (ABI, Visibility & Versioning):**
   - Build shared libraries with `-fPIC -fvisibility=hidden` and `-Wl,-z,defs`
     (catch undefined symbols at link time, except under sanitizers); export
     only explicit public symbols (`__attribute__((visibility("default")))`
     and/or a linker `--version-script`) and use opaque pointers (`struct ctx;`)
     to keep public ABIs stable across releases.
   - Set proper `SONAME` (`-Wl,-soname,lib<name>.so.<MAJOR>`) with standard
     symlinks (`lib<name>.so -> lib<name>.so.<MAJOR> -> lib<name>.so.<M.m.p>`),
     bumping `<MAJOR>` on breaking ABI changes.
   - Install public headers under `${includedir}/<name>/` and ship a
     `pkg-config` `.pc` file (and/or CMake `*Config.cmake`) so downstream
     consumers resolve include/link flags cleanly across sysroots.
4. **Service Integration, IPC & Yocto Packaging:**
   - Use standard Linux IPC and observability: Unix domain sockets, D-Bus,
     Netlink, and structured `journald` logging (`sd_journal_print`).
   - Ship a least-privilege `systemd` unit (`User=`, `Type=notify` when using
     `sd_notify`, `Restart=on-failure`, `WatchdogSec=`, `LimitMEMLOCK=` if
     using `mlockall()` with dropped caps, `NoNewPrivileges=yes`,
     `ProtectSystem=strict`, `ProtectHome=yes`, `PrivateTmp=yes`,
     `CapabilityBoundingSet=`, `RestrictAddressFamilies=AF_UNIX` — never leave
     `RestrictAddressFamilies=` empty, which disables all filtering; add
     `AF_INET`/`AF_INET6`/`AF_NETLINK`/`AF_CAN` only as needed).
   - Package cleanly in Yocto using standard classes (`cmake`, `meson`,
     `pkgconfig`, `systemd`), separating build-time `DEPENDS` from runtime
     `RDEPENDS:${PN}`, declaring `SYSTEMD_SERVICE:${PN}`, and respecting
     standard library package splits (versioned `lib*.so.*` in `${PN}`, headers/
     `.pc`/unversioned `.so` in `${PN}-dev`, `.a` archives in `${PN}-staticdev`).

## Verification, Style & Debugging
- Host/native tests: compile with `-fsanitize=address,undefined` (and
  `-fsanitize=thread` for multithreaded code).
- Target debugging & profiling: use `gdbserver` + cross-`gdb` against
  unstripped debug binaries, `strace -f -tt` for syscall failures, and `perf`
  for CPU hotspots.

```bash
# Formatting & static analysis
find src -type f \( -name '*.c' -o -name '*.h' -o -name '*.cpp' -o -name '*.hpp' \) \
  -exec clang-format --dry-run --Werror {} +
clang-tidy -p build src/*.c
cppcheck --enable=warning,performance,portability --error-exitcode=1 src/

# Shared library SONAME, exported symbols, linkage & ABI diff (build with -g / pass --d1 --d2 for DWARF type checks)
readelf -d build/lib<name>.so.<MAJOR> | grep -E 'SONAME|NEEDED'
nm -D --defined-only build/lib<name>.so.<MAJOR>
abidiff old/lib<name>.so.<MAJOR> build/lib<name>.so.<MAJOR>
```

See [references/embedded-c-checklist.md](./references/embedded-c-checklist.md)
for a pre-release C/C++ review checklist.
