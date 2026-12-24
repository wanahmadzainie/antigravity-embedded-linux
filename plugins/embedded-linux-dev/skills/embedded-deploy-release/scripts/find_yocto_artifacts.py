#!/usr/bin/env python3
"""Locate Yocto deploy artifacts across default or custom TMPDIR layouts.

Adapted from awesome-yocto-ai-agent-skills (MIT License, Copyright (c) 2026
Prashant Divate).
"""

from __future__ import annotations

import argparse
from pathlib import Path
import re
import sys


EXTENSIONS = (
    ".wic",
    ".wic.bmap",
    ".bmap",
    ".wic.gz",
    ".wic.bz2",
    ".wic.xz",
    ".wic.zst",
    ".img",
    ".img.gz",
    ".img.xz",
    ".img.zst",
    ".sdimg",
    ".ext4",
    ".squashfs",
    ".erofs",
    ".ubi",
    ".ubifs",
    ".mtdimg",
    ".dtb",
    ".dtbo",
    ".itb",
    ".efi",
    ".cpio.gz",
    ".cpio.zst",
    ".manifest",
    ".spdx.json",
    ".spdx.tar.zst",
    ".raucb",
    ".swu",
    ".mender",
    ".tar.gz",
    ".tar.bz2",
    ".tar.xz",
    ".tar.zst",
)

ARTIFACT_NAME_RE = re.compile(
    r"(?:^|[-_.])(?:Image|zImage|uImage|bzImage|fitImage|u-boot|SPL|MLO|"
    r"flash\.bin|fip|tf-a|arm-trusted-firmware|bl31|fw_dynamic|FlashLayout|"
    r"BOOT|boot\.bin|boot\.scr)(?:$|[-_.]|\d)"
)

SKIP_DIRS = {
    ".git",
    "downloads",
    "sstate-cache",
    "work",
    "work-shared",
    "pkgdata",
    "stamps",
    "buildstats",
    "sysroots-components",
    "sysroots-uninative",
    "sstate-control",
    "cache",
    "hosttools",
    "buildhistory",
    "log",
}


def non_negative_int(value: str) -> int:
    parsed = int(value)
    if parsed < 0:
        raise argparse.ArgumentTypeError("value must be >= 0")
    return parsed


def is_artifact(path: Path) -> bool:
    name = path.name
    return name.endswith(EXTENSIONS) or bool(ARTIFACT_NAME_RE.search(name))


def find_deploy_roots(root: Path) -> list[Path]:
    """Find deploy/images directories without descending into bulky cache trees."""
    if root.name == "images" and root.parent.name == "deploy":
        return [root]
    if root.name == "deploy" and (root / "images").is_dir():
        return [root / "images"]

    found: list[Path] = []

    def walk(directory: Path, depth: int):
        if depth > 5:
            return
        if directory.name == "deploy":
            images_dir = directory / "images"
            if images_dir.is_dir():
                found.append(images_dir)
            return
        try:
            entries = sorted(directory.iterdir(), key=lambda p: p.name)
        except OSError:
            return
        for entry in entries:
            if entry.is_symlink() or not entry.is_dir():
                continue
            if entry.name in SKIP_DIRS:
                continue
            walk(entry, depth + 1)

    walk(root, 0)
    return found


def iter_artifacts(target_root: Path):
    """Yield candidate artifact files and file-symlinks while pruning SKIP_DIRS."""
    if target_root.is_symlink():
        if not (target_root.exists() and target_root.is_dir()) and is_artifact(target_root):
            yield target_root
        return
    if target_root.is_file():
        if is_artifact(target_root):
            yield target_root
        return

    def walk(directory: Path):
        try:
            entries = sorted(directory.iterdir(), key=lambda p: p.name)
        except OSError:
            return
        for entry in entries:
            if entry.is_symlink():
                if entry.exists() and entry.is_dir():
                    continue
                if is_artifact(entry):
                    yield entry
            elif entry.is_dir():
                if entry.name in SKIP_DIRS:
                    continue
                yield from walk(entry)
            elif entry.is_file() and is_artifact(entry):
                yield entry

    yield from walk(target_root)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Find likely Yocto deploy artifacts under a build tree or deploy directory."
    )
    parser.add_argument(
        "path",
        nargs="?",
        default=".",
        help="Repository, build directory, or deploy/images directory",
    )
    parser.add_argument(
        "--machine",
        default="",
        help="Optional machine subdirectory filter (e.g., qemux86-64)",
    )
    parser.add_argument(
        "--limit",
        type=non_negative_int,
        default=200,
        help="Maximum artifacts to print",
    )
    args = parser.parse_args()

    if args.machine:
        if (
            args.machine in (".", "..")
            or "/" in args.machine
            or "\\" in args.machine
            or Path(args.machine).name != args.machine
        ):
            print(f"Invalid machine name: {args.machine!r}", file=sys.stderr)
            return 2

    root = Path(args.path).resolve()
    if not root.exists():
        print(f"Path does not exist: {root}", file=sys.stderr)
        return 2

    if args.limit == 0:
        return 0

    deploy_roots = find_deploy_roots(root)
    if args.machine:
        if deploy_roots:
            target_roots = [
                d / args.machine for d in deploy_roots if (d / args.machine).is_dir()
            ]
        elif root.name == args.machine and root.is_dir():
            target_roots = [root]
        elif (root / args.machine).is_dir():
            target_roots = [root / args.machine]
        else:
            target_roots = []

        if not target_roots:
            print(
                f"No deploy artifacts directory found for machine {args.machine!r} under {root}",
                file=sys.stderr,
            )
            return 1
    else:
        target_roots = deploy_roots if deploy_roots else [root]

    candidates: list[tuple[Path, int, str]] = []
    for target_root in target_roots:
        for path in iter_artifacts(target_root):
            if path.is_symlink():
                try:
                    target = str(path.readlink())
                except OSError:
                    target = "?"
                if path.exists():
                    try:
                        size = path.stat().st_size
                    except OSError:
                        size = 0
                    suffix = f" -> {target}"
                else:
                    size = 0
                    suffix = f" -> {target} [BROKEN]"
                candidates.append((path, size, suffix))
            else:
                try:
                    size = path.stat().st_size
                except OSError:
                    size = 0
                candidates.append((path, size, ""))

    for path, size, suffix in candidates[: args.limit]:
        print(f"{size:>12}  {path}{suffix}")

    if not candidates:
        print(f"No likely deploy artifacts found under {root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
