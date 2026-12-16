#!/usr/bin/env python3
"""Mechanical checks for a project that uses tiechui-workflow.

  check-docs.py [--root DIR]                 lint everything under DIR/docs
  check-docs.py [--root DIR] --card FILE     lint only the given card(s)
  check-docs.py [--root DIR] --rules         is the tiechui-workflow rules block current

Prints one finding per line as `path:line: message`.
Exit status: 0 clean, 1 findings, 2 usage error.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import unquote

REQUIRED_HEADINGS = (
    "目标",
    "验收标准",
    "不做",
    "依据",
    "测试切入点",
    "共享资源",
    "计划",
    "变更记录",
    "恢复笔记",
)
STATUSES = ("active", "blocked", "done", "abandoned")
OPEN_STATUSES = ("active", "blocked")
CLOSED_STATUSES = ("done", "abandoned")

ITEM = re.compile(r"^- \[([ xX])\] (.*)$")
FENCE = re.compile(r"^\s*(```|~~~)")
HEADING = re.compile(r"^## +(.+?)\s*$")
EVIDENCE = re.compile(r"\b[0-9a-f]{7,40}\b|\.verify/")
LINK = re.compile(r"\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
INLINE_CODE = re.compile(r"`[^`]*`")
SCHEME = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")
DECISION = re.compile(r"^(\d{4})-.+\.md$")
BANNER = "> **已作废**"
RULES = Path(__file__).resolve().parents[2] / "setup-workflow" / "RULES.md"
RULES_BLOCK = re.compile(r"<!-- tiechui-workflow:start -->.*?<!-- tiechui-workflow:end -->", re.S)
RULES_HOSTS = ("AGENTS.md", "CLAUDE.md", "GEMINI.md")
NO_DEPS = ("无", "none", "-", "n/a")


class Findings:
    def __init__(self, root: Path):
        self.root = root
        self.items: list[tuple[str, int, str]] = []

    def add(self, path: Path, line: int, message: str) -> None:
        try:
            shown = str(path.resolve().relative_to(self.root))
        except ValueError:
            shown = str(path)
        self.items.append((shown, line, message))


def read_lines(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8").splitlines()


def prose_lines(lines: list[str]):
    """Yield (lineno, text) for lines outside fenced code blocks."""
    fenced = False
    for number, text in enumerate(lines, 1):
        if FENCE.match(text):
            fenced = not fenced
            continue
        if not fenced:
            yield number, text


def card_status(lines: list[str]) -> tuple[str | None, int]:
    for number, text in enumerate(lines, 1):
        if text.startswith("## "):
            break
        match = re.match(r"^Status:\s*(\S+)", text)
        if match:
            return match.group(1), number
    return None, 1


def split_proof(body: str) -> list[str] | None:
    match = re.search(r"证明[:：](.*)$", body)
    if not match:
        return None
    return [part.strip() for part in match.group(1).split("→")]


def check_proof(findings: Findings, path: Path, number: int, label: str, checked: bool, body: str) -> None:
    parts = split_proof(body)
    if parts is None or len(parts) < 2 or not parts[0] or not parts[1]:
        findings.add(path, number, f"{label}: proof must read `证明：<command or path> → <expected>`")
        return
    if checked and (len(parts) < 3 or not EVIDENCE.search(parts[-1])):
        findings.add(path, number, f"{label}: checked box needs evidence, append `→ <commit SHA or .verify/ path>`")


def find_cycle(deps: dict[str, list[str]]) -> list[str] | None:
    state: dict[str, int] = {}

    def visit(node: str, trail: list[str]) -> list[str] | None:
        state[node] = 1
        for nxt in deps.get(node, []):
            if nxt not in deps:
                continue
            if state.get(nxt) == 1:
                return trail + [node, nxt]
            if state.get(nxt) is None:
                found = visit(nxt, trail + [node])
                if found:
                    return found
        state[node] = 2
        return None

    for start in deps:
        if state.get(start) is None:
            found = visit(start, [])
            if found:
                return found
    return None


def lint_card(findings: Findings, path: Path, location: str | None = None) -> None:
    lines = read_lines(path)

    status, status_line = card_status(lines)
    if status is None:
        findings.add(path, 1, "missing `Status:` line (one of %s)" % ", ".join(STATUSES))
    elif status not in STATUSES:
        findings.add(path, status_line, f"Status `{status}` is not one of {', '.join(STATUSES)}")
    elif location == "tasks" and status not in OPEN_STATUSES:
        findings.add(path, status_line, f"Status `{status}` card belongs in docs/archive/tasks/, not docs/tasks/")

    header = "\n".join(lines[: next((i for i, t in enumerate(lines) if t.startswith("## ")), len(lines))])
    if not re.search(r"^Created:\s*\d{4}-\d{2}-\d{2}\s*$", header, re.M):
        findings.add(path, 1, "missing `Created: YYYY-MM-DD` line")
    branch = re.search(r"^Branch:\s*(\S*)", header, re.M)
    if branch and not branch.group(1).startswith("task/"):
        findings.add(path, 1, "`Branch:` must read task/<slug>")

    sections: dict[str, list[tuple[int, str]]] = {}
    section_line: dict[str, int] = {}
    current = None
    for number, text in prose_lines(lines):
        match = HEADING.match(text)
        if match:
            current = match.group(1)
            sections.setdefault(current, [])
            section_line.setdefault(current, number)
        elif current is not None and not text.lstrip().startswith("<!--"):
            sections[current].append((number, text))

    for heading in REQUIRED_HEADINGS:
        if heading not in sections:
            findings.add(path, 1, f"missing section `## {heading}`")

    unchecked: list[str] = []

    seen: set[str] = set()
    acceptance = [(n, ITEM.match(t)) for n, t in sections.get("验收标准", [])]
    acceptance = [(n, m) for n, m in acceptance if m]
    if "验收标准" in sections and not acceptance:
        findings.add(path, section_line["验收标准"], "验收标准 has no `- [ ] A1 ...` items")
    for number, match in acceptance:
        checked, body = match.group(1) != " ", match.group(2)
        ident = re.match(r"(A\d+)\b", body)
        label = ident.group(1) if ident else "acceptance item"
        if not ident:
            findings.add(path, number, "acceptance item needs an id such as A1")
        elif label in seen:
            findings.add(path, number, f"duplicate id {label}")
        seen.add(label)
        if not checked:
            unchecked.append(label)
        check_proof(findings, path, number, label, checked, body)

    steps: dict[str, tuple[int, bool]] = {}
    deps: dict[str, list[str]] = {}
    plan = sections.get("计划", [])
    plan_items = [(n, ITEM.match(t)) for n, t in plan]
    plan_items = [(n, m) for n, m in plan_items if m]
    if "计划" in sections and not plan_items:
        findings.add(path, section_line["计划"], "计划 has no `- [ ] S1 ...` steps")
    for number, match in plan_items:
        checked, body = match.group(1) != " ", match.group(2)
        ident = re.match(r"(S\d+)\b", body)
        label = ident.group(1) if ident else "plan step"
        if not ident:
            findings.add(path, number, "plan step needs an id such as S1")
        elif label in steps:
            findings.add(path, number, f"duplicate id {label}")
        else:
            steps[label] = (number, checked)
        if not checked:
            unchecked.append(label)

        dep = re.search(r"依赖[:：]\s*([^|]*)", body)
        if not dep:
            findings.add(path, number, f"{label}: missing `依赖：` (write 无 when there is none)")
        elif ident:
            value = dep.group(1).strip()
            ids = re.findall(r"S\d+", value)
            if not ids and value.lower() not in NO_DEPS:
                findings.add(path, number, f"{label}: `依赖：` must be 无 or step ids, got `{value}`")
            deps[label] = ids
        if not re.search(r"可写[:：]\s*[^|\s]", body):
            findings.add(path, number, f"{label}: missing `可写：`")
        check_proof(findings, path, number, label, checked, body)

    for label, wanted in deps.items():
        number, checked = steps.get(label, (1, False))
        for other in wanted:
            if other == label:
                findings.add(path, number, f"{label} depends on itself")
            elif other not in steps:
                findings.add(path, number, f"{label} depends on {other}, which is not in 计划")
            elif checked and not steps[other][1]:
                findings.add(path, number, f"{label} is checked but its dependency {other} is not")
    cycle = find_cycle(deps)
    if cycle:
        findings.add(path, section_line.get("计划", 1), "dependency cycle: " + " → ".join(cycle))

    if status == "done" and unchecked:
        findings.add(path, status_line, "Status is done but these are unchecked: " + ", ".join(unchecked))

    if "不做" in sections and not any(t.lstrip().startswith("- ") for _, t in sections["不做"]):
        findings.add(path, section_line["不做"], "不做 needs at least one item (write `- 无` when nothing is excluded)")
    for number, text in sections.get("依据", []):
        if "docs/archive" in text:
            findings.add(path, number, "依据 cites docs/archive, which is never a source")


def lint_links(findings: Findings, root: Path, path: Path) -> None:
    archive = (root / "docs" / "archive").resolve()
    for number, text in prose_lines(read_lines(path)):
        for target in LINK.findall(INLINE_CODE.sub("", text)):
            if SCHEME.match(target) or target.startswith("#"):
                continue
            target = unquote(target.split("#", 1)[0].split("?", 1)[0])
            if not target:
                continue
            resolved = (root / target.lstrip("/") if target.startswith("/") else path.parent / target).resolve()
            if resolved == archive or archive in resolved.parents:
                findings.add(path, number, f"link into docs/archive from the current area: {target}")
            elif not resolved.exists():
                findings.add(path, number, f"broken link: {target}")


def lint_docs(findings: Findings, root: Path) -> tuple[int, int]:
    docs = root / "docs"
    design = sorted((docs / "design").rglob("*.md")) if (docs / "design").is_dir() else []
    tasks = sorted((docs / "tasks").glob("*.md")) if (docs / "tasks").is_dir() else []

    current = design + tasks + [p for p in (root / "AGENTS.md", docs / "backlog.md") if p.is_file()]
    for path in current:
        lint_links(findings, root, path)
    for path in tasks:
        lint_card(findings, path, location="tasks")

    archived_tasks = docs / "archive" / "tasks"
    if archived_tasks.is_dir():
        for path in sorted(archived_tasks.glob("*.md")):
            status, line = card_status(read_lines(path))
            if status not in CLOSED_STATUSES:
                findings.add(path, line, f"archived card must be done or abandoned, got `{status}`")

    for sub in ("design", "decisions"):
        folder = docs / "archive" / sub
        if not folder.is_dir():
            continue
        for path in sorted(folder.rglob("*.md")):
            first = next((t for t in read_lines(path) if t.strip()), "")
            if not first.startswith(BANNER):
                findings.add(path, 1, f"archived file must start with the `{BANNER}` banner")

    numbers: dict[str, list[Path]] = {}
    for folder in (docs / "design" / "decisions", docs / "archive" / "decisions"):
        if folder.is_dir():
            for path in sorted(folder.glob("*.md")):
                match = DECISION.match(path.name)
                if match:
                    numbers.setdefault(match.group(1), []).append(path)
    for number, paths in numbers.items():
        if len(paths) > 1:
            for path in paths:
                findings.add(path, 1, f"decision number {number} is used by {len(paths)} records")

    return len(tasks), len(current)


def lint_rules(findings: Findings, root: Path) -> str:
    current = RULES.read_text(encoding="utf-8").strip()
    found = False
    for name in RULES_HOSTS:
        path = root / name
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        match = RULES_BLOCK.search(text)
        if not match:
            continue
        found = True
        if match.group(0).strip() != current:
            line = text.count("\n", 0, match.start()) + 1
            findings.add(path, line, "tiechui-workflow rules block is out of date; rerun /setup-workflow")
    return "rules: current" if found else "rules: no block (prototype mode)"


def resolve_card(root: Path, raw: str) -> Path:
    candidate = Path(raw)
    if candidate.is_file():
        return candidate.resolve()
    under_root = root / candidate
    if not candidate.is_absolute() and under_root.is_file():
        return under_root.resolve()
    return candidate


def card_context(default_root: Path, card: Path) -> tuple[Path, str | None]:
    parts = card.parts
    if len(parts) >= 3 and parts[-3:-1] == ("docs", "tasks"):
        return card.parents[2], "tasks"
    if len(parts) >= 4 and parts[-4:-1] == ("docs", "archive", "tasks"):
        return card.parents[3], "archive"
    return default_root, None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", default=None, help="checkout to lint (default: current directory)")
    parser.add_argument("--card", action="append", default=[], help="lint only this card; repeatable")
    parser.add_argument("--rules", action="store_true", help="check only that the rules block matches the installed pack")
    args = parser.parse_args()

    explicit_root = args.root is not None
    root = Path(args.root or ".").resolve()
    if not root.is_dir():
        print(f"check-docs: no such directory: {root}", file=sys.stderr)
        return 2
    findings = Findings(root)

    if args.rules:
        summary = lint_rules(findings, root)
    elif args.card:
        cards = [resolve_card(root, c) for c in args.card]
        for raw, card in zip(args.card, cards):
            if not card.is_file():
                print(f"check-docs: no such card: {raw}", file=sys.stderr)
                return 2
        for card in cards:
            inferred_root, location = card_context(root, card)
            card_root = root if explicit_root else inferred_root
            if location != "archive":
                lint_links(findings, card_root, card)
            lint_card(findings, card, location=location)
        summary = f"cards: {len(cards)}"
    else:
        cards_n, files_n = lint_docs(findings, root)
        summary = f"cards: {cards_n}, files: {files_n}"

    for path, line, message in sorted(findings.items):
        print(f"{path}:{line}: {message}")
    if findings.items:
        print(f"check-docs: {len(findings.items)} finding(s)")
        return 1
    print(f"check-docs: OK ({summary})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
