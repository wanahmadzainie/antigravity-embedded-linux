# Embedded Linux Release Security Checklist

## Boot & Hardware Attack Surface
- [ ] JTAG / SWD locked or fused appropriately for production hardware
- [ ] Boot chain anti-rollback counters (OTP/eFuse, TF-A `NV_CTR`, or TPM NV)
      configured where hardware supports them
- [ ] U-Boot interactive prompt disabled (`CONFIG_BOOTDELAY=-2` +
      `CONFIG_CMDLINE=n`) or authenticated; FIT configurations signed with
      `required = "conf";` and `CONFIG_LEGACY_IMAGE_FORMAT=n`
- [ ] `dm-verity` root hash delivered from signed boot chain with
      `restart_on_corruption` / `panic_on_corruption` (and persistent encrypted
      data keys sealed by TPM/OP-TEE where required)
- [ ] Unused kernel debug/filesystem/network modules disabled or unbuilt
- [ ] Hardware RNG (`/dev/hwrng`) or TPM/HSM verified if present on board

## OS, Accounts & Network Services
- [ ] `debug-tweaks`, `allow-empty-password`, `empty-root-password`,
      `allow-root-login`, and `PermitRootLogin yes` removed from production
      images
- [ ] All custom daemons run as dedicated non-root users with `systemd`
      sandboxing (`NoNewPrivileges=yes`, `ProtectSystem=strict`, `PrivateTmp=yes`)
- [ ] Host firewall (`nftables` / `iptables`) restricts inbound ports to only
      required interfaces and services
- [ ] SSH configured with strong ciphers/KEX/MACs, key auth preferred, banners
      free of OS version disclosure
- [ ] File permissions clean: no world-writable files, no unowned/ungrouped
      files, no group-writable system `PATH` dirs (`/sbin`, `/usr/sbin`)

## Supply Chain & Compliance
- [ ] All recipe `SRCREV` and `SRC_URI[sha256sum]` hashes pinned
- [ ] SPDX SBOM and CVE JSON/summary archived with release `SHA256SUMS`
- [ ] All high/critical unpatched CVEs triaged (patched, mitigated, or
      documented via `CVE_STATUS`)
- [ ] No hardcoded passwords, private keys, or internal tokens in rootfs or VCS
