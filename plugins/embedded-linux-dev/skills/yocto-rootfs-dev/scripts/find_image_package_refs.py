#!/usr/bin/env python3
"""Find package references across Yocto manifests, pkgdata, buildhistory, graphs, and layers.

Adapted from awesome-yocto-ai-agent-skills (MIT License, Copyright (c) 2026
Prashant Divate).
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys


SEARCH_SUFFIXES = (
    ".manifest",
    ".dot",
    ".txt",
    ".json",
    ".csv",
    ".conf",
    ".bb",
    ".bbappend",
    ".inc",
)

BINARY_SUFFIXES = (
    ".wic",
    ".ext4",
    ".squashfs",
    ".erofs",
    ".ubi",
    ".ubifs",
    ".mtdimg",
    ".dtb",
    ".dtbo",
    ".itb",
    ".bin",
    ".elf",
    ".img",
    ".iso",
    ".rpm",
    ".ipk",
    ".deb",
    ".gz",
    ".xz",
    ".zst",
    ".bz2",
    ".tar",
    ".tgz",
    ".so",
    ".o",
    ".a",
    ".pyc",
    ".raucb",
    ".swu",
    ".mender",
    ".packaged",
)

SEARCH_HINTS = (
    "installed-package",
    "package-depends",
    "buildhistory",
    "pkgdata",
)

SKIP_DIRS = {
    ".git",
    "downloads",
    "sstate-cache",
    "work",
    "work-shared",
    "sysroots-components",
    "sysroots-uninative",
    "stamps",
    "cache",
    "buildstats",
    "sstate-control",
    "hosttools",
    "log",
    "rpm",
    "ipk",
    "deb",
    "spdx",
    "licenses",
    "sdk",
    "debugsources",
    "extended",
    "runtime-reverse",
    "runtime-rprovides",
    "shlibs2",
    "kernel-depmod",
}


def non_negative_int(value: str) -> int:
    parsed = int(value)
    if parsed < 0:
        raise argparse.ArgumentTypeError("value must be >= 0")
    return parsed


def should_scan(path: Path, rel_path: Path) -> bool:
    lowered_name = path.name.lower()
    if lowered_name.endswith(BINARY_SUFFIXES):
        return False
    if lowered_name.endswith(SEARCH_SUFFIXES):
        return True
    lowered_rel = rel_path.as_posix().lower()
    return any(hint in lowered_rel for hint in SEARCH_HINTS)


def iter_candidate_files(root: Path):
    if root.is_file():
        if not root.name.lower().endswith(BINARY_SUFFIXES):
            yield root
        return

    def walk(directory: Path):
        try:
            entries = sorted(directory.iterdir(), key=lambda p: p.name)
        except OSError:
            return
        for entry in entries:
            if entry.is_symlink():
                continue
            if entry.is_dir():
                if entry.name in SKIP_DIRS:
                    continue
                yield from walk(entry)
            elif entry.is_file():
                try:
                    rel = entry.relative_to(root)
                except ValueError:
                    rel = Path(entry.name)
                if should_scan(entry, rel):
                    yield entry

    yield from walk(root)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Search Yocto manifests, pkgdata, buildhistory, graphs, and metadata for a package."
    )
    parser.add_argument(
        "path", nargs="?", default=".", help="Build directory, file, or repository root"
    )
    parser.add_argument("package", help="Package or recipe name to search for")
    parser.add_argument(
        "--limit",
        type=non_negative_int,
        default=120,
        help="Maximum matching lines to print",
    )
    args = parser.parse_args()

    if not args.package.strip():
        print("Package search string must not be empty", file=sys.stderr)
        return 2

    root = Path(args.path).resolve()
    if not root.exists():
        print(f"Path does not exist: {root}", file=sys.stderr)
        return 2

    if args.limit == 0:
        return 0

    needle = args.package.lower()
    count = 0
    for path in iter_candidate_files(root):
        try:
            with path.open("rb") as handle:
                head = handle.read(4096)
                if not head or b"\x00" in head:
                    continue
                handle.seek(0)
                for number, raw_bytes in enumerate(handle, 1):
                    line = raw_bytes.decode("utf-8", errors="replace")
                    if needle in line.lower():
                        print(f"{path}:{number}: {line.rstrip()[:220]}")
                        count += 1
                        if count >= args.limit:
                            return 0
        except OSError:
            continue

    if count == 0:
        print(f"No references to {args.package!r} found under {root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
