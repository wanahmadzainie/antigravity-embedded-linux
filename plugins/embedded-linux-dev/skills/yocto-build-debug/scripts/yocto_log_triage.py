#!/usr/bin/env python3
"""Scan Yocto/BitBake build logs for recent high-signal failure lines.

Adapted from awesome-yocto-ai-agent-skills (MIT License, Copyright (c) 2026
Prashant Divate).
"""

from __future__ import annotations

import argparse
from collections import deque
from pathlib import Path
import sys


PATTERNS = (
    "ERROR:",
    "WARNING:",
    "FATAL:",
    "ExecutionError",
    "Function failed:",
    "failed with exit code",
    "Fetcher failure",
    "Unable to fetch URL",
    "Traceback (most recent call last):",
    "QA Issue",
    "Nothing PROVIDES",
    "Nothing RPROVIDES",
    "No recipes available",
    "depends on layer",
    "but this layer is not enabled",
    "installed-vs-shipped",
    "installed but not shipped",
    "ParseError",
    "ExpansionError",
    "fatal error:",
    ": error:",
    "undefined reference to",
    "CMake Error",
    "make: ***",
    "FAILED:",
    "cannot find -l",
)

SKIP_DIRS = {
    ".git",
    "downloads",
    "sstate-cache",
    "deploy",
    "pkgdata",
    "stamps",
    "sysroots-components",
    "sysroots-uninative",
    "buildstats",
    "sstate-control",
    "cache",
    "hosttools",
    "buildhistory",
    "work-shared",
    "recipe-sysroot",
    "recipe-sysroot-native",
    "packages-split",
    "package",
    "image",
    "git",
    "sources-unpack",
    "build",
    "pseudo",
    "deploy-debs",
    "deploy-ipks",
    "deploy-rpms",
    "license-destdir",
    "spdx-work",
    "spdx-3.0",
}


def non_negative_int(value: str) -> int:
    parsed = int(value)
    if parsed < 0:
        raise argparse.ArgumentTypeError("value must be >= 0")
    return parsed


def is_matching_log(entry: Path, include_run: bool) -> bool:
    name = entry.name
    if name in ("bitbake-cookerdaemon.log", "cooker.log"):
        return True
    if name.startswith("log.do_"):
        return True
    if include_run and name.startswith("run.do_"):
        return True
    if name.endswith(".log") and entry.parent.parent.name == "cooker":
        return True
    return False


def iter_logs(root: Path, include_run: bool = False):
    """Yield matching BitBake log files while pruning bulky non-log trees."""
    if root.is_file():
        yield root
        return

    def walk(directory: Path, in_work: bool):
        if in_work:
            temp_dir = directory / "temp"
            if temp_dir.is_dir() and not temp_dir.is_symlink():
                yield from walk(temp_dir, False)
                return

        try:
            entries = list(directory.iterdir())
        except OSError:
            return

        for entry in entries:
            if entry.is_symlink():
                continue
            if entry.is_dir():
                if entry.name in SKIP_DIRS:
                    continue
                next_in_work = in_work or entry.name == "work"
                yield from walk(entry, next_in_work)
            elif entry.is_file() and is_matching_log(entry, include_run):
                yield entry

    yield from walk(root, root.name == "work")


def safe_mtime(path: Path) -> float:
    try:
        return path.stat().st_mtime
    except OSError:
        return 0.0


def scan_log(path: Path, tail: int) -> list[tuple[int, str]]:
    selected: deque[tuple[int, str]] = deque(maxlen=tail)
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for number, raw_line in enumerate(handle, 1):
            stripped = raw_line.strip()
            if not stripped or stripped.startswith("DEBUG:"):
                continue
            if any(pattern in stripped for pattern in PATTERNS):
                selected.append((number, stripped))
    return list(selected)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Scan Yocto build logs (newest first) for likely failure causes."
    )
    parser.add_argument(
        "path", nargs="?", default=".", help="Build directory, log file, or repository root"
    )
    parser.add_argument(
        "--limit",
        type=non_negative_int,
        default=80,
        help="Maximum total matched lines to print",
    )
    parser.add_argument(
        "--tail",
        type=non_negative_int,
        default=10,
        help="Maximum matched lines to show per log file (default: 10)",
    )
    parser.add_argument(
        "--include-run",
        action="store_true",
        help="Also scan run.do_* wrapper scripts",
    )
    args = parser.parse_args()

    root = Path(args.path).resolve()
    if not root.exists():
        print(f"Path does not exist: {root}", file=sys.stderr)
        return 2

    if args.limit == 0 or args.tail == 0:
        return 0

    logs = sorted(iter_logs(root, include_run=args.include_run), key=safe_mtime, reverse=True)

    matches = 0
    for log in logs:
        try:
            selected = scan_log(log, args.tail)
        except OSError:
            continue
        if not selected:
            continue
        print(f"\n== {log} ==")
        for number, line in selected:
            if matches >= args.limit:
                return 0
            print(f"{number}: {line[:240]}")
            matches += 1
            if matches >= args.limit:
                return 0

    if matches == 0:
        print(f"No high-signal log lines found under {root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
