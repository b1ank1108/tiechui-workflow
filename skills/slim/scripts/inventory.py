#!/usr/bin/env python3
"""Inventory the text agents read in a project, for /slim.

Usage: inventory.py [--root DIR] [--section-min BYTES] [--skip DIR ...]

Prints every agent-facing file with how often it is loaded and its size, then
the size of each `##` section in files of at least --section-min bytes.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

SKIP_DIRS = {".git", ".worktrees", ".verify", "node_modules", "target", "dist", "build", ".venv", "__pycache__"}
ALWAYS = {"AGENTS.md", "CLAUDE.md", "GEMINI.md"}
TOOL_DIRS = {".agents", ".claude", ".cursor", ".codex", ".gemini"}
BLOCK = re.compile(r"<!-- tiechui-workflow:start -->.*?<!-- tiechui-workflow:end -->", re.S)


def load_class(rel: Path) -> str | None:
    parts = rel.parts
    if rel.name in ALWAYS:
        return "always" if len(parts) == 1 else f"always in {rel.parent}/"
    if rel.name == "CONTEXT.md" and len(parts) == 1:
        return "on demand"
    if parts[:2] == ("docs", "design"):
        if rel.name in {"how-to-verify.md", "glossary.md"} and len(parts) == 3:
            return "every task"
        return "on demand"
    if rel.suffix in {".md", ".mdc"} and any(p in {"skills", "rules"} for p in parts[:-1]) and parts[0] in TOOL_DIRS:
        return "on demand"
    return None


def git_ignored(folder: Path, names: list[str]) -> set[str]:
    """Directories .gitignore excludes. Rules in .git/info/exclude are the user's
    private choice to keep docs out of the repository, not a sign they are unread."""
    if not names:
        return set()
    result = subprocess.run(["git", "-C", str(folder), "-c", "core.excludesFile=/dev/null", "check-ignore", "--no-index", "-v", "--stdin"],
                            input="\n".join(str(folder / n) for n in names), capture_output=True, text=True)
    ignored = set()
    for line in result.stdout.splitlines():
        source, _, path = line.partition("\t")
        if "info/exclude" not in source.split(":", 1)[0]:
            ignored.add(Path(path).name)
    return ignored


def sections(text: str) -> list[tuple[str, int]]:
    found, title, size = [], "(top)", 0
    for line in text.splitlines(keepends=True):
        if line.startswith("## "):
            found.append((title, size))
            title, size = line.strip(), 0
        else:
            size += len(line.encode())
    found.append((title, size))
    return [s for s in found if s[1]]


def collect(root: Path, skip: list[str]) -> list[tuple[str, Path]]:
    rows = []
    for folder, dirs, files in os.walk(root):
        here = Path(folder)
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not (d.startswith(".") and d not in TOOL_DIRS)
                   and str((here / d).relative_to(root)) not in skip]
        ignored = git_ignored(here, dirs)
        dirs[:] = [d for d in dirs if d not in ignored]
        for name in files:
            rel = (here / name).relative_to(root)
            load = load_class(rel)
            if load:
                rows.append((load, rel))
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=".")
    parser.add_argument("--section-min", type=int, default=4000)
    parser.add_argument("--skip", action="append", default=[], help="directory relative to root to leave out (vendored or reference code)")
    args = parser.parse_args()
    root = Path(args.root).resolve()

    rows = collect(root, args.skip)
    if not rows:
        print(f"No agent-facing text under {root}")
        return 0

    order = lambda row: (not row[0].startswith("always"), row[0] != "every task", str(row[1]))
    totals: dict[str, int] = {}
    print("load\tbytes\tmanaged\tpath")
    for load, rel in sorted(rows, key=order):
        text = (root / rel).read_text(encoding="utf-8", errors="replace")
        size = len(text.encode())
        block = BLOCK.search(text)
        managed = len(block.group(0).encode()) if block else 0
        totals[load] = totals.get(load, 0) + size
        print(f"{load}\t{size}\t{managed}\t{rel}")

    print("\nTotals: " + "; ".join(f"{load} {size}" for load, size in totals.items()))

    print(f"\n## Sections of files >= {args.section_min} bytes")
    for load, rel in sorted(rows, key=order):
        text = (root / rel).read_text(encoding="utf-8", errors="replace")
        if len(text.encode()) < args.section_min:
            continue
        print(f"{rel} ({load})")
        for title, size in sorted(sections(text), key=lambda s: -s[1]):
            print(f"  {size}\t{title}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
