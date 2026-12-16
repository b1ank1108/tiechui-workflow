#!/usr/bin/env python3
"""Write the brief for one unit of a task card, so no field is retyped or forgotten.

  brief.py --card FILE --step S2[,S3] --align TEXT --worktree DIR [--note TEXT]

Prints the brief to stdout. Exit status: 0 ok, 2 usage error, including a
worktree whose branch is not task/<slug> or task/<slug>-<step>.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

WORKER = Path(__file__).resolve().parent.parent / "WORKER.md"
STEP = re.compile(r"^- \[[ xX]\] (S\d+)\s+(.*)$")


def git(cwd: Path, *args: str) -> str:
    result = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else ""


def field(body: str, name: str, last: bool = False) -> str:
    match = re.search(rf"{name}[:：]\s*({'.*' if last else '[^|]*'})", body)
    return match.group(1).strip() if match else ""


def section(text: str, heading: str) -> str:
    match = re.search(rf"^## {heading}\s*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    body = re.sub(r"<!--.*?-->", "", match.group(1), flags=re.S) if match else ""
    return " ".join(body.split()) or "none"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--card", required=True, help="task card")
    parser.add_argument("--step", required=True, help="step id, or a chain such as S2,S3")
    parser.add_argument("--align", required=True, help="existing code to match, and the interface this unit adds or changes")
    parser.add_argument("--worktree", required=True, help="the checkout the unit runs in: the task worktree, or a step worktree")
    parser.add_argument("--note", help="extra directives, such as the issues of a fix round")
    args = parser.parse_args()

    card = Path(args.card).resolve()
    if not card.is_file():
        print(f"brief: no such card: {args.card}", file=sys.stderr)
        return 2
    text = card.read_text(encoding="utf-8")
    steps = {m.group(1): m.group(2) for m in map(STEP.match, text.splitlines()) if m}
    wanted = [s.strip() for s in args.step.split(",") if s.strip()]
    unknown = [s for s in wanted if s not in steps]
    if not wanted or unknown:
        print(f"brief: not in 计划: {', '.join(unknown) or args.step}", file=sys.stderr)
        return 2

    worktree = Path(args.worktree).resolve()
    listing = git(worktree, "worktree", "list", "--porcelain")
    repo = Path(listing.splitlines()[0].split(" ", 1)[1]) if listing else worktree
    declared = re.search(r"^Branch:\s*task/(\S+)", text, re.M)
    stem = card.parent.name if card.name == "card.md" else card.stem
    slug = declared.group(1) if declared else re.sub(r"^\d{4}-\d{2}-\d{2}-", "", stem)
    branch = git(worktree, "rev-parse", "--abbrev-ref", "HEAD")
    if branch and not re.fullmatch(rf"task/{re.escape(slug)}(-\S+)?", branch):
        print(f"brief: {worktree} is on {branch}, not task/{slug} or a step branch of it", file=sys.stderr)
        return 2

    lines = [
        f"Read {WORKER} before anything else. It is the contract for this unit.",
        "",
        f"Task card (read only): {card}",
        f"Goal: {section(text, '目标')}",
        f"Out of scope: {section(text, '不做')}",
        f"Test seams: {section(text, '测试切入点')}",
        f"Decisions since the card was written (they override 依据): {section(text, '变更记录')}",
    ]
    for step in wanted:
        body = steps[step]
        lines += [
            f"Unit {step}: {body.split('|')[0].strip()}",
            f"  May write: {field(body, '可写')}",
            f"  Proof: {field(body, '证明', last=True)}",
        ]
    lines += [
        f"Working directory: {worktree}",
        f"Evidence directory: {repo / '.verify' / slug}/",
        f"Align with: {args.align}",
        f"Commit: one commit per step on {branch or 'the current branch'}",
    ]
    if args.note:
        lines.append(f"Note: {args.note}")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
