#!/usr/bin/env python3
"""Count how often agents opened each agent-facing doc of a project, for /slim.

Usage: reads.py [--root DIR] [--days N] [--home DIR] [--skip DIR ...]

Reads Claude Code, Codex, and Antigravity session records, and keeps only the
paths of files opened by file-reading tools or by `cat`/`sed`/`head`/`tail`/
`less` in shell commands. Prompts, replies, and tool output are never read
into memory beyond locating those paths. Prints the coverage, then one line
per agent-facing file with its load class, size, read count, and age in days.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import sys
import time
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from inventory import collect  # noqa: E402

READ_TOOLS = {"Read", "read_file", "view_file", "ReadFile"}
SHELL_READ = re.compile(r"(?:^|[;&|]\s*|\s)(?:cat|sed\s+-n\s+\S+|head(?:\s+-n?\s*\d+)?|tail(?:\s+-n?\s*\d+)?|less|bat)\s+((?:[^\s;&|<>]+\s*)+)")
AGY_READ = re.compile(rb'read_file.{0,4}\{"Path":"([^"]+)"')


def shell_paths(command: str, cwd: str | None) -> list[str]:
    found = []
    for group in SHELL_READ.findall(command):
        for token in group.split():
            if token.startswith("-") or not re.search(r"\.(md|mdc|txt)$", token):
                continue
            path = token.strip("'\"")
            found.append(path if os.path.isabs(path) or not cwd else os.path.join(cwd, path))
    return found


def claude_reads(home: Path, root: Path, since: float) -> tuple[Counter, int]:
    reads: Counter = Counter()
    sessions = 0
    projects = home / ".claude" / "projects"
    prefix = re.sub(r"[^A-Za-z0-9-]", "-", str(root))
    folders = [f for f in projects.iterdir() if f.name == prefix or f.name.startswith(prefix + "--worktrees-")] if projects.is_dir() else []
    for folder in folders:
        for log in folder.glob("*.jsonl"):
            if log.stat().st_mtime < since:
                continue
            sessions += 1
            cwd = str(root)
            with log.open(encoding="utf-8", errors="replace") as handle:
                lines = [line for line in handle if '"tool_use"' in line]
            for line in lines:
                record = json.loads(line)
                message = record.get("message") or {}
                cwd = record.get("cwd") or cwd
                for block in message.get("content") or []:
                    if not isinstance(block, dict) or block.get("type") != "tool_use":
                        continue
                    args = block.get("input") or {}
                    if block.get("name") in READ_TOOLS and args.get("file_path"):
                        reads[args["file_path"]] += 1
                    elif block.get("name") == "Bash":
                        reads.update(shell_paths(args.get("command", ""), cwd))
    return reads, sessions


def codex_reads(home: Path, root: Path, since: float) -> tuple[Counter, int]:
    reads: Counter = Counter()
    sessions = 0
    base = home / ".codex" / "sessions"
    for log in base.rglob("*.jsonl") if base.is_dir() else []:
        if log.stat().st_mtime < since:
            continue
        cwd = None
        counted = False
        with log.open(encoding="utf-8", errors="replace") as handle:
            lines = handle.readlines()
        for line in lines:
            record = json.loads(line)
            payload = record.get("payload") or {}
            if record.get("type") in ("session_meta", "turn_context") and payload.get("cwd"):
                cwd = payload["cwd"]
            if not cwd or not (cwd == str(root) or cwd.startswith(str(root) + "/")):
                continue
            if not counted:
                sessions += 1
                counted = True
            if payload.get("type") not in ("function_call", "custom_tool_call"):
                continue
            text = payload.get("arguments") or payload.get("input") or ""
            for quoted, template in re.findall(r'"(?:cmd|command)"\s*:\s*"((?:[^"\\]|\\.)*)"|cmd:\s*`([^`]*)`', text):
                command = template
                if quoted:
                    try:
                        command = json.loads(f'"{quoted}"')
                    except json.JSONDecodeError:
                        continue
                reads.update(shell_paths(command, cwd))
    return reads, sessions


def antigravity_reads(home: Path, root: Path, since: float) -> tuple[Counter, int]:
    reads: Counter = Counter()
    sessions = 0
    base = home / ".gemini" / "antigravity-cli" / "conversations"
    needle = (str(root) + "/").encode()
    for db in base.glob("*.db") if base.is_dir() else []:
        if db.stat().st_mtime < since:
            continue
        try:
            conn = sqlite3.connect(f"file:{db}?mode=ro&immutable=1", uri=True)
            rows = conn.execute("select metadata from steps").fetchall()
            conn.close()
        except sqlite3.Error:
            continue
        hits = [m.decode("utf-8", "replace") for (meta,) in rows for m in AGY_READ.findall(meta or b"")]
        mine = [h for h in hits if h.startswith(str(root) + "/")]
        if mine or any(needle in (meta or b"") for (meta,) in rows[:50]):
            sessions += 1
            reads.update(mine)
    return reads, sessions


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=".")
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--home", default=str(Path.home()))
    parser.add_argument("--skip", action="append", default=[])
    args = parser.parse_args()
    root = Path(args.root).resolve()
    home = Path(args.home)
    since = time.time() - args.days * 86400

    total: Counter = Counter()
    coverage = []
    for name, reader in (("claude", claude_reads), ("codex", codex_reads), ("antigravity", antigravity_reads)):
        reads, sessions = reader(home, root, since)
        coverage.append(f"{name} {sessions} sessions")
        for path, count in reads.items():
            resolved = Path(path)
            try:
                rel = resolved.resolve().relative_to(root) if resolved.is_absolute() else Path(path)
            except ValueError:
                continue
            parts = rel.parts
            if parts[:1] == (".worktrees",) and len(parts) > 2:
                rel = Path(*parts[2:])
            total[str(rel)] += count

    print(f"Root: {root}")
    print(f"Window: last {args.days} days; " + "; ".join(coverage))
    print("load\tbytes\treads\tage_days\tpath")
    now = time.time()
    for load, rel in sorted(collect(root, args.skip), key=lambda row: (not row[0].startswith("always"), row[0] != "every task", str(row[1]))):
        info = (root / rel).stat()
        born = getattr(info, "st_birthtime", info.st_mtime)
        print(f"{load}\t{info.st_size}\t{total.get(str(rel), 0)}\t{int((now - born) // 86400)}\t{rel}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
