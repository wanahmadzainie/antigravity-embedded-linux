# Yocto Build System & CI Checklist

## Reproducibility & Layer Boundaries
- [ ] All layers pinned to exact commit SHAs via `bitbake-setup`, `kas`, or
      manifest (no floating branches in release builds)
- [ ] Distro policy isolated in `conf/distro/*.conf`, hardware in
      `conf/machine/*.conf`, apps in dedicated software layers
- [ ] `local.conf` kept minimal (only host-local parallelism, `DL_DIR`,
      `SSTATE_DIR`, and `MACHINE`/`DISTRO` selection)
- [ ] Release-appropriate `UNPACKDIR` / `S` conventions followed (Styhead 5.1+
      uses `UNPACKDIR`; Scarthgap 5.0 LTS uses `WORKDIR`)

## Caching, SDK & Automated Verification
- [ ] `DL_DIR` and `SSTATE_DIR` preserved outside disposable `build/` trees (and
      `SSTATE_MIRRORS` + `BB_SIGNATURE_HANDLER = "OEEquivHash"` + `BB_HASHSERVE`
      configured for team/CI builds)
- [ ] `INHERIT += "rm_work"` considered for disk-constrained CI runners (while
      excluding actively debugged recipes via `RM_WORK_EXCLUDE`)
- [ ] `bitbake -c populate_sdk <image>` builds cleanly for application teams
- [ ] Smoke tests verified with `runqemu` / `bitbake -c testimage` or
      `oe-selftest` where applicable
- [ ] `bitbake-layers show-layers` and `bitbake-layers show-appends` show zero
      unintended or dangling `.bbappend` files
