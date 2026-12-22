# Embedded Linux C/C++ Application & Library Review Checklist

## Correctness & Robustness
- [ ] All `read()`, `write()`, `send()`, `recv()` handle `EINTR` and short I/O
- [ ] `CLOCK_MONOTONIC` used for elapsed-time/timeout calculations (not wall clock)
- [ ] All file descriptors closed on error paths (and opened with `O_CLOEXEC`)
- [ ] Signal handlers only set `volatile sig_atomic_t` or use `signalfd`
- [ ] No hardcoded temp paths in `/etc` or fixed predictable paths in `/tmp`
- [ ] No `system()` / `popen()` with unsanitized input (prefer `execve` / `posix_spawn`)
- [ ] Sensitive buffers (keys, tokens, passwords) erased via `explicit_bzero()`
- [ ] Network/TLS clients verify peer certificates and hostnames (TLS 1.2+/1.3)

## Cross-Compile, Portability & Packaging Readiness
- [ ] Clean build with `-Wall -Wextra` on both host and cross-compiler
- [ ] 64-bit time & file offsets enabled consistently distro-wide on legacy
      32-bit `glibc >= 2.34` targets (`arm`, `i386`: `_FILE_OFFSET_BITS=64`,
      `_TIME_BITS=64`; `riscv32` glibc and `musl >= 1.2` use 64-bit `time_t`
      natively)
- [ ] Build system honors external `CC`, `CXX`, `AR`, `RANLIB`, `CFLAGS`,
      `CXXFLAGS`, `LDFLAGS`, `PKG_CONFIG_SYSROOT_DIR`, `PKG_CONFIG_LIBDIR`,
      `PREFIX`, `DESTDIR`
- [ ] No hardcoded `/usr/include` or `/usr/lib` paths breaking Yocto sysroots
- [ ] `readelf -h` / `readelf -d` confirms target architecture, ABI, `SONAME`,
      and minimal `NEEDED` libs
- [ ] `systemd` unit handles graceful `SIGTERM` shutdown cleanly

## Shared & Static Libraries
- [ ] Built with `-fPIC -fvisibility=hidden -Wl,-z,defs`; only public symbols
      exported (verified with `nm -D --defined-only` and `abidiff` with
      unstripped DWARF debug info across releases)
- [ ] Proper `SONAME` (`lib<name>.so.<MAJOR>`) and versioned symlinks installed
- [ ] Public headers, `pkg-config` `.pc`, and/or CMake config installed cleanly
- [ ] Yocto packaging preserves `${PN}` (`lib*.so.*`), `${PN}-dev` (headers,
      `.pc`, unversioned `.so`), and `${PN}-staticdev` (`.a`) without `dev-so`
      QA errors
