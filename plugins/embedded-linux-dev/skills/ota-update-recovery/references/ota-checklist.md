# OTA Update & Rollback Sign-Off Checklist

## Storage & Data Safety
- [ ] `Slot A` and `Slot B` are fully isolated; live rootfs is never modified
      in place
- [ ] Bootloader/firmware updates use atomic hardware slot switching (eMMC
      `boot0`/`boot1` `PARTITION_CONFIG`, dual-bank NOR, or UEFI Capsule/PSA FWU)
- [ ] Persistent `/data` partition survives slot swaps cleanly (atomic
      `tmp -> fsync -> rename -> fsync(dir)` writes, backward-compatible schema
      migrations, and no stale `overlayfs` upperdir shadowing new `/etc` fixes)
- [ ] Bootloader environment/slot state writes are redundant and power-cut safe

## Security & Trust
- [ ] Update bundles are cryptographically signed with protected release keys
      (dev keys rejected in production images)
- [ ] Public trust anchors live on read-only/authenticated storage; key
      rotation/revocation and dead-RTC (1970 clock) X.509 handling verified
- [ ] Target hardware/compatibility string and version anti-rollback enforced
- [ ] Transport uses authenticated TLS 1.2+/1.3 with certificate verification

## Failure Injection & Fleet Rollout
- [ ] Simulated power loss mid-download and mid-flash leaves device bootable
- [ ] Deliberate bad-kernel or failed-service image triggers automatic rollback
      via `bootcount` + `systemd-boot-check-no-failures` / `boot-complete.target`
- [ ] Watchdog catches hung boot or stalled init before boot confirmation
- [ ] Staged/canary rollout plan verified before fleet-wide deployment
