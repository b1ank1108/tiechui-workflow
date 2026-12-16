#!/usr/bin/env python3
"""Summarize a repository's history for /garden and /ambition.

Usage: history.py [--root DIR] [--days N | --all] [--limit N]

Prints the window, commit counts, fix and revert commits with the files they
touched, the most-changed files, merged pull requests, workaround and
suppression markers added in the window, and the markers in the tree now.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from collections import Counter, defaultdict

FIX = re.compile(r"^(fix|hotfix|bugfix)\b|\b(bug|regression)\b|修复|修正", re.I)
REVERT = re.compile(r"^revert\b|回退|回滚", re.I)
MERGED_PR = re.compile(r"^Merge pull request #(\d+)|\(#(\d+)\)$")
LOCKFILES = re.compile(r"(^|/)(Cargo\.lock|package-lock\.json|pnpm-lock\.yaml|yarn\.lock|poetry\.lock|uv\.lock|go\.sum)$")
NOT_CODE = re.compile(LOCKFILES.pattern + r"|\.(md|mdx|txt|rst|adoc)$")
MARKERS = {
    "TODO/FIXME/HACK/XXX": r"\b(TODO|FIXME|HACK|XXX)\b",
    "workaround/临时": r"workaround|temporar(y|ily)|临时|绕过",
    "legacy/fallback/兼容": r"\blegacy\b|\bfallback\b|兼容|backward.?compat",
    "lint suppression": r"eslint-disable|biome-ignore|\bnoqa\b|nolint|#\[allow\(|@SuppressWarnings|pylint: ?disable",
    "type escape": r"@ts-ignore|@ts-expect-error|\bas any\b|: any\b|type: ?ignore|#\s*type:\s*ignore|\bunsafe\s*\{",
}
# Coarse POSIX ERE for git -G; the Python patterns above do the real matching.
PICKAXE = ("TODO|FIXME|HACK|XXX|[Ww]orkaround|[Tt]emporar|临时|绕过|[Ll]egacy|[Ff]allback|兼容|[Cc]ompat|"
           "eslint-disable|biome-ignore|noqa|nolint|allow\\(|SuppressWarnings|pylint|ts-ignore|ts-expect-error|"
           "as any|: any|ignore|unsafe")
SEP = "\x1f"


def git(root: str, *args: str) -> str:
    result = subprocess.run(["git", "-C", root, *args], capture_output=True, text=True, errors="replace")
    if result.returncode != 0:
        sys.exit(f"history.py: git {' '.join(args[:2])} failed: {result.stderr.strip()}")
    return result.stdout


def since_args(days: int | None) -> list[str]:
    return [f"--since={days} days ago"] if days else []


def commits(root: str, days: int | None) -> list[dict]:
    out = git(root, "log", "HEAD", *since_args(days), f"--format=%x1e%h{SEP}%ad{SEP}%p{SEP}%s", "--date=short", "--name-only")
    found = []
    for chunk in out.split("\x1e")[1:]:
        head, _, names = chunk.partition("\n")
        sha, date, parents, subject = head.split(SEP, 3)
        files = [n for n in names.splitlines() if n.strip()]
        found.append({"sha": sha, "date": date, "merge": len(parents.split()) > 1, "subject": subject, "files": files})
    return found


def added_markers(root: str, days: int | None) -> dict[str, list[str]]:
    out = git(root, "log", "HEAD", *since_args(days), "-G", PICKAXE, "-p", "--unified=0", "--no-color", "--no-merges", "--format=%x1e%h")
    hits: dict[str, list[str]] = defaultdict(list)
    sha = path = ""
    for line in out.split("\n"):
        if line.startswith("\x1e"):
            sha = line[1:]
        elif line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else ""
        elif line.startswith("+") and path and not NOT_CODE.search(path):
            for name, pattern in MARKERS.items():
                if re.search(pattern, line[1:]):
                    hits[name].append(f"{sha} {path}")
    return hits


def tree_markers(root: str) -> Counter:
    files = subprocess.run(["git", "-C", root, "grep", "-I", "-l", "-E", PICKAXE, "--", "."],
                           capture_output=True, text=True, errors="replace").stdout.split("\n")
    counts: Counter = Counter()
    code = [f for f in files if f and not NOT_CODE.search(f)]
    if not code:
        return counts
    lines = subprocess.run(["git", "-C", root, "grep", "-I", "-h", "-E", PICKAXE, "--", *code],
                           capture_output=True, text=True, errors="replace").stdout.split("\n")
    for line in lines:
        for name, pattern in MARKERS.items():
            if re.search(pattern, line):
                counts[name] += 1
    return counts


def files_line(files: list[str], shown: int = 4) -> str:
    extra = f" (+{len(files) - shown})" if len(files) > shown else ""
    return ", ".join(files[:shown]) + extra if files else "-"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=".")
    window = parser.add_mutually_exclusive_group()
    window.add_argument("--days", type=int, default=30)
    window.add_argument("--all", action="store_true")
    parser.add_argument("--limit", type=int, default=40)
    args = parser.parse_args()
    days = None if args.all else args.days
    root = git(args.root, "rev-parse", "--show-toplevel").strip()

    log = commits(root, days)
    plain = [c for c in log if not c["merge"]]
    fixes = [c for c in plain if FIX.search(c["subject"]) and not REVERT.search(c["subject"])]
    reverts = [c for c in plain if REVERT.search(c["subject"])]
    prs = [c for c in log if MERGED_PR.search(c["subject"])]
    churn = Counter(f for c in plain for f in c["files"] if not LOCKFILES.search(f))

    print(f"Root: {root}")
    print(f"Window: {'all history' if days is None else f'last {days} days'}")
    print(f"Commits: {len(log)} ({len(log) - len(plain)} merges); fixes {len(fixes)}; reverts {len(reverts)}; merged PRs {len(prs)}")
    if log:
        print(f"Range: {log[-1]['date']} .. {log[0]['date']}")

    for title, rows in (("Fix commits", fixes), ("Reverts", reverts), ("Merged PRs", prs)):
        print(f"\n## {title}")
        for c in rows[: args.limit]:
            print(f"{c['sha']} {c['date']} {c['subject']} | {files_line(c['files'])}")
        if len(rows) > args.limit:
            print(f"... {len(rows) - args.limit} more")
        if not rows:
            print("none")

    print("\n## Most-changed files")
    for path, count in churn.most_common(args.limit) or [("none", 0)]:
        print(f"{count}\t{path}")

    print("\n## Markers added in the window (commit path)")
    added = added_markers(root, days)
    if not added:
        print("none")
    for name in MARKERS:
        if added.get(name):
            seen = list(dict.fromkeys(added[name]))
            print(f"{name}: {len(added[name])} lines; e.g. {'; '.join(seen[:5])}")

    print("\n## Markers in the tree now (lines)")
    now = tree_markers(root)
    print("; ".join(f"{name} {now[name]}" for name in MARKERS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
