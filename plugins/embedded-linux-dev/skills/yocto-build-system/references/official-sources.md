# Official Yocto Project & BitBake Documentation Sources

Prefer primary sources in this order before relying on third-party articles or
generic snippets:

1. **Checked-out workspace** (`conf/layer.conf`, `LAYERSERIES_COMPAT`, `kas*.yml`,
   `bitbake --version`, local classes in `meta/classes*`).
2. **Yocto Project Documentation:** <https://docs.yoctoproject.org/> (select the
   docs version matching the workspace's target Yocto release branch).
3. **BitBake User Manual:** <https://docs.yoctoproject.org/bitbake/>
4. **Official Source Trees:** <https://git.yoctoproject.org/> and
   <https://git.openembedded.org/> (prefer official Git servers over GitHub
   mirrors for release status, branches, and upstream authority).
5. **OpenEmbedded Layer Index:** <https://layers.openembedded.org/>
6. **Vendor BSP docs:** Only for board-specific flashing, boot switches, or
   proprietary SoC flows.

Verify online whenever answering time-sensitive questions ("latest", "current
LTS", active support window, security advisories, or live CVE status).

## Primary Manual Quick Map

| Topic | Official URL |
| :--- | :--- |
| **Yocto Docs Root** | <https://docs.yoctoproject.org/> |
| **Overview & Concepts** | <https://docs.yoctoproject.org/overview-manual/index.html> |
| **Development Tasks Manual** | <https://docs.yoctoproject.org/dev-manual/index.html> |
| **Reference Manual (Vars / Classes / Tasks)** | <https://docs.yoctoproject.org/ref-manual/index.html> |
| **Variables Glossary** | <https://docs.yoctoproject.org/ref-manual/variables.html> |
| **Migration Guides & Release Notes** | <https://docs.yoctoproject.org/migration-guides/index.html> |
| **BSP Guide** | <https://docs.yoctoproject.org/bsp-guide/index.html> |
| **Kernel Development Manual** | <https://docs.yoctoproject.org/kernel-dev/index.html> |
| **SDK / eSDK Manual** | <https://docs.yoctoproject.org/sdk-manual/index.html> |
| **Test Environment Manual** | <https://docs.yoctoproject.org/test-manual/index.html> |
| **BitBake Syntax & Operators** | <https://docs.yoctoproject.org/bitbake/bitbake-user-manual/bitbake-user-manual-metadata.html> |
| **BitBake Fetchers** | <https://docs.yoctoproject.org/bitbake/bitbake-user-manual/bitbake-user-manual-fetching.html> |
| **BitBake Execution & Signatures** | <https://docs.yoctoproject.org/bitbake/bitbake-user-manual/bitbake-user-manual-execution.html> |

## Release & Repository Note
- Modern Yocto Project development has transitioned away from updating the
  legacy monolithic `poky` `master` branch toward `bitbake-setup` and
  individual `bitbake`, `openembedded-core`, `meta-yocto`, and `yocto-docs`
  repositories; always inspect the target repository's release branch before
  recommending `poky` vs `bitbake-setup` / `kas` workflows.

## Quick Workspace Discovery Patterns
```bash
rg -n "LAYERSERIES_COMPAT|BBFILE_COLLECTIONS|LAYERDEPENDS|BBFILE_PATTERN" .
rg -n "MACHINE|DISTRO|IMAGE_INSTALL|IMAGE_FEATURES|PACKAGECONFIG" conf meta-* */conf 2>/dev/null || true
rg -n "PREFERRED_PROVIDER|PREFERRED_VERSION|VIRTUAL-RUNTIME|INIT_MANAGER" .
```
