#!/usr/bin/env python3
"""List what the user typed to Claude Code, Codex, and Antigravity recently, with credentials masked.

  prompts.py [--days N] [--project DIR | --all] [--out FILE] [--home DIR]

Prints the counts to stdout and writes the prompts, grouped by session, to FILE
(default: one private file under ~/.cache, overwritten by every run; its path is
the last line of stdout).
--home reads histories copied from another machine instead of this account's.
Pasted attachments are never read. Exit status: 0 ok, 2 usage error.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Iterator, NamedTuple

LIMIT = 400
LISTING = Path.home() / ".cache" / "tiechui-workflow" / "retro-prompts.md"
MASK = "<已脱敏>"
TOKEN = r"A-Za-z0-9_\-+="
KEY = r"(?:pass(?:word|wd)?|pwd|secret|token|api[_-]?key|access[_-]?key|private[_-]?key|authorization|bearer|cookie|密码|口令|密钥|令牌)"
# Over-masking is the intended failure mode: a lost word costs the analysis little.
REDACTIONS = (
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|$)", re.S), MASK),
    (re.compile(rf"(?i)({KEY}[\w-]*[\"']?\s*[:=]\s*)([\"'])(?:\\.|(?!\2).)*\2"), rf"\1\2{MASK}\2"),
    (re.compile(r"(?i)\b((?:set-)?cookie|authorization)(\s*[:=]\s*)[^'\"\n]+"), rf"\1\2{MASK}"),
    (re.compile(r"(://[^/\s:@]+:)[^@\s]+@"), rf"\1{MASK}@"),
    (re.compile(r"(?<![\w/])([\w.\-]+:)[^\s:@/]+@(?=[\w\-]+\.)"), rf"\1{MASK}@"),
    (re.compile(rf"(?i)({KEY}(?![A-Za-z])[\"']?\s*(?:是|为|[:=：])?\s*[\"']?)(?!<已脱敏>|[\"':=：])[!-~]{{4,}}"), rf"\1{MASK}"),
    (re.compile(r"\b(?:sk-|gh[pousr]_|xox[abprs]-|AKIA|AIza|eyJ)[A-Za-z0-9_\-.]{12,}"), MASK),
    (re.compile(rf"(?<![{TOKEN}])(?=[{TOKEN}]*[a-z])(?=[{TOKEN}]*[A-Z])(?=[{TOKEN}]*\d)[{TOKEN}]{{24,}}"), MASK),
)
# Next to a host, a bare run of letters and digits is treated as its password.
HOST = re.compile(r"(?i)\b(?:\d{1,3}(?:\.\d{1,3}){3}|ssh|root)\b")
BARE_SECRET = re.compile(r"(?<![!-~])(?=[!-~]*[A-Za-z])(?=[!-~]*\d)[A-Za-z0-9!#$%^&*_+\-=~?]{8,}(?![!-~])")
SESSION_ID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")
COMMAND = re.compile(r"[/$][a-z][\w:-]*")


class Prompt(NamedTuple):
    ts: float
    tool: str
    project: str
    session: str
    text: str


def rows(path: Path) -> Iterator[dict]:
    if not path.is_file():
        return
    with path.open(encoding="utf-8", errors="replace") as lines:
        for line in lines:
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict):
                yield row


def config_dir(home: Path | None, variable: str, default: str) -> Path:
    if home is None:
        return Path(os.environ.get(variable) or Path.home() / default)
    return home / default


def claude(path: Path, since: float) -> Iterator[Prompt]:
    for row in rows(path):
        ts = row.get("timestamp", 0) / 1000
        if ts >= since:
            yield Prompt(ts, "claude", row.get("project", ""), row.get("sessionId", ""), row.get("display", ""))


def antigravity(path: Path, since: float) -> Iterator[Prompt]:
    for row in rows(path):
        ts = row.get("timestamp", 0) / 1000
        if ts >= since and row.get("type") != "shell":
            yield Prompt(ts, "antigravity", row.get("workspace", ""), row.get("conversationId", ""), row.get("display", ""))


def codex(path: Path, since: float) -> Iterator[Prompt]:
    recent = [row for row in rows(path) if row.get("ts", 0) >= since]
    wanted = {row.get("session_id") for row in recent}
    cwd = {}
    for session in (path.parent / "sessions").rglob("*.jsonl"):
        match = SESSION_ID.search(session.name)
        if match and match.group(0) in wanted:
            meta = next(rows(session), {}).get("payload")
            cwd[match.group(0)] = meta.get("cwd", "") if isinstance(meta, dict) else ""
    for row in recent:
        session = row.get("session_id", "")
        yield Prompt(row["ts"], "codex", cwd.get(session, ""), session, row.get("text", ""))


def main_checkout(start: Path) -> Path:
    result = subprocess.run(["git", "-C", str(start), "worktree", "list", "--porcelain"], capture_output=True, text=True)
    first = result.stdout.splitlines()[0] if result.returncode == 0 and result.stdout else ""
    return Path(first.removeprefix("worktree ")) if first.startswith("worktree ") else start


def inside(project: str, root: Path) -> bool:
    if not project:
        return False
    path = Path(project).resolve()
    return path == root or root in path.parents


def clean(text: str) -> tuple[str, int, bool]:
    masked = 0
    rules = REDACTIONS + ((BARE_SECRET, MASK),) if HOST.search(text) else REDACTIONS
    for pattern, replacement in rules:
        text, count = pattern.subn(replacement, text)
        masked += count
    text = " ".join(text.split())
    if len(text) <= LIMIT:
        return text, masked, False
    return f"{text[:LIMIT]}…(+{len(text) - LIMIT} 字)", masked, True


def stamp(ts: float, fmt: str) -> str:
    return time.strftime(fmt, time.localtime(ts))


def ranked(counter: Counter, at_least: int = 1) -> list[str]:
    return [f"  {count}× {item}" for item, count in counter.most_common() if count >= at_least]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--days", type=int, default=14)
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--project", type=Path, help="default: the repository containing the current directory")
    scope.add_argument("--all", action="store_true", help="every project")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--home", type=Path)
    args = parser.parse_args()
    if args.days < 1:
        parser.error("--days must be at least 1")

    now = time.time()
    since = now - args.days * 86400
    home = args.home
    histories = {
        claude: config_dir(home, "CLAUDE_CONFIG_DIR", ".claude") / "history.jsonl",
        codex: config_dir(home, "CODEX_HOME", ".codex") / "history.jsonl",
        antigravity: (home or Path.home()) / ".gemini" / "antigravity-cli" / "history.jsonl",
    }
    root = None if args.all else main_checkout((args.project or Path.cwd()).resolve()).resolve()
    window = [prompt for read, path in histories.items() for prompt in read(path, since) if prompt.text.strip()]
    found = sorted((p for p in window if root is None or inside(p.project, root)), key=lambda p: p.ts)
    unplaced = 0 if root is None else sum(1 for p in window if not p.project)

    sessions: dict[tuple[str, str], list[tuple[Prompt, str]]] = {}
    truncated = 0
    masked: Counter = Counter()
    verbatim: Counter = Counter()
    commands: Counter = Counter()
    for prompt in found:
        text, hits, cut = clean(prompt.text)
        masked[prompt.tool] += hits
        truncated += cut
        command = COMMAND.match(text)
        if command:
            commands[command.group(0)] += 1
        if not COMMAND.fullmatch(text):
            verbatim[text] += 1
        key = (prompt.tool, prompt.session or f"{prompt.project}@{stamp(prompt.ts, '%Y-%m-%d')}")
        sessions.setdefault(key, []).append((prompt, text))

    tools = Counter(prompt.tool for prompt in found)
    print(f"Window: {stamp(since, '%Y-%m-%d')} .. {stamp(now, '%Y-%m-%d')} ({args.days} days)")
    print(f"Scope: {'all projects' if root is None else f'{root} and its worktrees'}")
    print(f"Prompts: {len(found)} in {len(sessions)} sessions" + "".join(f", {tool} {count}" for tool, count in sorted(tools.items())))
    if unplaced:
        print(f"Left out: {unplaced} prompts with no recorded project (rerun with --all to include them)")
    if not found:
        return 0
    print(f"Masked: {sum(masked.values())} values; truncated: {truncated} prompts over {LIMIT} chars")
    print("Read from (values masked):")
    for read, path in histories.items():
        if path.is_file():
            print(f"  {path} ({masked[read.__name__]})")
    if root is None:
        print("By project:", *ranked(Counter(prompt.project or "(unknown)" for prompt in found)), sep="\n")
    print("Said 3+ times verbatim:", *ranked(verbatim, 3), sep="\n")
    print("Commands:", *ranked(commands), sep="\n")

    lines = []
    for (tool, _), entries in sessions.items():
        first = entries[0][0]
        lines.append(f"\n## {stamp(first.ts, '%Y-%m-%d')} {tool} {first.project or '(unknown)'} · {len(entries)} prompts")
        lines += [f"- {stamp(prompt.ts, '%H:%M')} {text}" for prompt, text in entries]
    out = args.out or LISTING
    out.parent.mkdir(parents=True, exist_ok=True)
    out.touch(mode=0o600)
    out.write_text("\n".join(lines).lstrip() + "\n", encoding="utf-8")
    print(f"Listing: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
