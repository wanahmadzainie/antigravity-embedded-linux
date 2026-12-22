---
name: bsp-multi-agent
description: >-
  Use this skill when planning or running multi-agent Antigravity CLI (agy)
  workflows (/swarm, /teamwork, run_workflow, or parallel subagents) across
  Linux kernel, Yocto BSP, and target hardware verification tasks.
---

# Multi-Agent Antigravity (`agy`) Playbook for Embedded Linux BSP

Coordinate multiple agents across kernel, Yocto, and hardware repositories
without file collisions, BitBake lock conflicts, or target board races.

## 1. Multi-Repo Launch Pattern
Start `agy` with every relevant repo and reference folder mounted:

```bash
agy --add-dir /path/to/linux \
    --add-dir /path/to/u-boot \
    --add-dir /path/to/meta-bsp \
    --add-dir /path/to/yocto-workspace \
    --add-dir /path/to/schematics
```

## 2. Role & Workspace Allocation Rules
| Role | Workspace Mode | Ownership |
| :--- | :--- | :--- |
| Schematics / Datasheet / Codebase Researcher | `inherit` (read-only) | Extracts pinmux, register maps, legacy behavior |
| Bootloader / Kernel / DT Author | `share` (Git worktree) | Edits U-Boot/TF-A/OpenSBI, `arch/*/boot/dts/`, `drivers/`, `defconfig` |
| Yocto BSP / Rootfs Author | `share` (Git worktree) | Edits `meta-bsp/` recipes, machine conf, systemd/Busybox |
| Userspace / Validation Author | `share` (Git worktree) | Edits C/C++ apps, shell scripts, validation suites |
| Build & Hardware-in-the-Loop Verifier | `inherit` (single owner) | Owns BitBake builds, TFTP/SSH deploy, target reboots |

- Use `share` instead of `branch` for Linux kernel trees to avoid duplicating
  multi-gigabyte Git objects.
- Assign **strictly disjoint file paths** to every parallel authoring worker.

## 3. Hard Concurrency Guardrails
1. **Single BitBake Owner:** Never run two BitBake processes against the same
   `build/` directory (`bitbake.lock`). Merge author worktrees first, then let
   the Verifier trigger one clean build.
2. **Single Target Hardware Owner:** Never let two agents simultaneously SSH,
   flash/deploy boot artifacts (TFTP/DFU/fastboot/SWUpdate), toggle
   GPIOs/watchdog, or reboot the same physical board.
3. **Land & Review Work Before Killing Workers:** Inspect `git diff` /
   `git log` and merge or cherry-pick commits from `share` workspaces into the
   main branch before calling `kill` (killing a worker deletes its worktree).
4. **Secret Hygiene Across Swarm Boards:** Never embed passwords, private SSH
   keys, API tokens, or customer secrets in swarm briefs or shared messages
   (briefs are visible to all workers and persisted in logs).

## 4. Choosing the Right Orchestration Primitive
- **`/grill-me` -> `/plan`:** Always align on pinmux, memory map, recipe scope,
  and file ownership before spawning parallel workers.
- **Parallel subagents (`invoke_subagent`):** Scoped one-off delegation (e.g.,
  read-only codebase/schematic research or isolated tasks reporting directly
  back to the parent agent).
- **`/swarm`:** Parallel implementation + independent verification on a shared
  board (monitor with `Alt+S`, jump with `Alt+J`, approve with `Ctrl+K`).
- **`/teamwork`:** Coordinated autonomous agent team for large multi-milestone
  BSP, kernel, or platform projects.
- **`run_workflow`:** Deterministic fan-out/fan-in pipelines (e.g., 4 parallel
  read-only review angles over a kernel patch series, then aggregate).
- **`/goal`:** Autonomous single-owner build -> diagnose -> fix -> rebuild loop.
