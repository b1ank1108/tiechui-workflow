#!/usr/bin/env python3
"""List every piece of task work in a repository, so no session loses track of it.

  tasks.py [--root DIR] [--trunk BRANCH]

One line per task worktree or unmerged task/* branch, tab-separated:
  <slug>  <branch>  <state>  <record>  merged=yes|no  dirty=yes|no  locks=<names>|-
State: 进行中 (active card), 阻塞 (blocked card), 待合并 (done card, branch not merged),
已放弃 (abandoned card), 无状态 (card without a Status line),
已合并 (done card on a merged branch: safe to remove), 小任务 (restatement only),
预览 (preview worktree), 无记录 (nothing records what it is for). merged=yes on a
branch with no commits of its own only means nothing was committed yet.
Exit status: 0 ok, 2 not a git repository.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

STATE = {"active": "进行中", "blocked": "阻塞", "done": "待合并", "abandoned": "已放弃"}


def git(cwd: Path, *args: str) -> str:
    result = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else ""


def trunk_of(repo: Path) -> str:
    remote = git(repo, "symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    if remote:
        return remote.removeprefix("origin/")
    for name in ("main", "master"):
        if git(repo, "rev-parse", "--verify", "--quiet", f"refs/heads/{name}"):
            return name
    return git(repo, "rev-parse", "--abbrev-ref", "HEAD")


def worktrees(repo: Path) -> dict[str, Path]:
    found, path = {}, None
    for line in git(repo, "worktree", "list", "--porcelain").splitlines():
        if line.startswith("worktree "):
            path = Path(line.removeprefix("worktree "))
        elif line.startswith("branch refs/heads/task/") and path is not None:
            found[line.removeprefix("branch refs/heads/")] = path
    return found


def card_for(slug: str, checkout: Path | None, repo: Path) -> tuple[Path | None, str | None]:
    candidates = [repo / ".verify" / slug / "card.md"]
    if checkout is not None:
        for folder in ("docs/tasks", "docs/archive/tasks"):
            candidates += sorted((checkout / folder).glob("*.md"))
    for path in candidates:
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        branch = re.search(r"^Branch:\s*task/(\S+)", text, re.M)
        if path.name == "card.md" or (branch and branch.group(1) == slug):
            status = re.search(r"^Status:\s*(\S+)", text, re.M)
            return path, status.group(1) if status else None
    return None, None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", default=".", help="any checkout of the repository")
    parser.add_argument("--trunk", help="base branch (default: origin/HEAD, else main or master)")
    args = parser.parse_args()

    listing = git(Path(args.root), "worktree", "list", "--porcelain")
    if not listing:
        print(f"tasks: not a git repository: {args.root}", file=sys.stderr)
        return 2
    repo = Path(listing.splitlines()[0].removeprefix("worktree "))
    trunk = args.trunk or trunk_of(repo)
    checkouts = worktrees(repo)
    unmerged = set(git(repo, "branch", "--no-merged", trunk, "--list", "task/*", "--format=%(refname:short)").split())
    locks = {}
    for owner in sorted((repo / ".verify" / ".locks").glob("*/owner")):
        holder = owner.read_text(encoding="utf-8").split()
        if holder:
            locks.setdefault(holder[0], []).append(owner.parent.name)

    rows = []
    for branch in sorted(set(checkouts) | unmerged):
        slug = branch.removeprefix("task/")
        checkout = checkouts.get(branch)
        card, status = card_for(slug, checkout, repo)
        restatement = repo / ".verify" / slug / "restatement.md"
        merged = branch not in unmerged
        if slug.startswith("preview-"):
            state, record = "预览", "-"
        elif card is not None:
            state, record = STATE.get(status or "", status or "无状态"), str(card)
            if merged and status in ("done", "abandoned"):
                state = "已合并"
        elif restatement.is_file():
            state, record = "小任务", str(restatement)
        else:
            state, record = "无记录", "-"
        dirty = bool(checkout and git(checkout, "status", "--porcelain"))
        rows.append([slug, branch, state, record, f"merged={'yes' if merged else 'no'}",
                     f"dirty={'yes' if dirty else 'no'}", "locks=" + (",".join(locks.get(slug, [])) or "-")])

    print(f"repo: {repo}\ttrunk: {trunk}\ttasks: {len(rows)}")
    for row in rows:
        print("\t".join(row))
    return 0


if __name__ == "__main__":
    sys.exit(main())
