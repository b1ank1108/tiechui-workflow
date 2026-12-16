---
name: slim
description: Audit the text agents read in this project (AGENTS.md, CLAUDE.md, docs/design, project-local skills and rules) - measure what loads every session or every task, count how often agents actually opened each file, then turn mechanically enforceable rules into checks or scripts, delete what restates the code or is stale, move misplaced sections where they are read only when needed, and keep judgment calls short. Reports first; work starts only on the items the user picks. Use for /slim.
disable-model-invocation: true
---

# slim: text that earns its place

Every byte an agent reads each session or each task costs context, and a rule buried in a long file gets skipped. A rule a check enforces is never skipped and costs nothing. This command finds the text that should become a check, a script, a shorter line, or nothing, and does the items the user picks.

Document conventions: [../new-task/DOCS.md](../new-task/DOCS.md). Talk to the user in Chinese; questions follow DOCS.md "Asking the user".

**Scope**: the current project's agent-facing text. Not this pack's skills, not the user's global instructions. The tiechui-workflow rules block in `AGENTS.md` belongs to `/setup-workflow`: count its size, never edit it. A path in the user's message narrows the scope to it.

## 1. Measure

```
python3 <this directory>/scripts/inventory.py --root <repo> [--skip <dir>]
python3 <this directory>/scripts/reads.py --root <repo> --days 30 [--skip <dir>]
```

- `inventory.py` lists each file with its load class (`always`: every session; `every task`; `on demand`), bytes, and the bytes of the managed rules block, then the sections of files over 4 KB by size. Directories `.gitignore` excludes are skipped; `--skip` leaves out vendored or reference code it does not.
- `reads.py` counts how often Claude Code, Codex, and Antigravity sessions opened each file, from their tool calls only, never prompts, replies, or tool output. Its first line says how many sessions each tool covered. A file young enough that the window does not cover it (`age_days` below the window) has no meaningful count. Reads by shell commands it does not recognize are missed, so a low count is a lead, not proof.
- Never open the session records yourself.

## 2. Classify

Read the files and sections that weigh most: `always` first, then `every task`, then `on demand` files that are large or never read. Put each rule or statement in one class:

| Class | Looks like | Action |
|---|---|---|
| Restates code | "`parse()` returns a `Result`", a list of files that `ls` shows | Delete |
| Enforceable | "never touch `~/.x`", "do not hand-edit `<generated file>`", "always run X after Y", naming or layout rules | A check at the highest layer that works: structure or type, then a lint, CI, or pre-commit check whose message names what to do instead, then a test. Then delete the prose |
| A procedure | A long run of manual steps (set these variables, start that, then this) | A script in the repo; the doc keeps the one command and what it proves |
| Misplaced | Test commands in an `always` file; one feature's details in `how-to-verify.md` | Move it to where it is read only when needed, leaving a one-line pointer |
| Stale | Routes, paths, commands, or flags the code no longer has | Fix or archive per DOCS.md |
| Judgment | A trade-off or a "first X, then Y" a check cannot decide | Keep, shortened |
| Never read | A file no session opened in the window and old enough to have been | Delete, merge, or keep with the reason |

Check before claiming: open the code a "restates" or "stale" item points at; look for an existing check before proposing a new one (`/garden` may have added it).

## 3. Report and pick

```
## 现状
每个会话加载 <n> KB；每次任务读 <n> KB；按需 <n> KB
读取统计：<窗口>；claude <n> 个会话，codex <n>，antigravity <n>；从没被读过：<文件，或“无”>

## 建议
- S1 <文件 § 小节>（<大小>，<加载频率>）→ <删 / 改成检查 / 写成脚本 / 挪到 X / 改正>
  依据：<为什么>
  通过标准：<做完怎样算成功，能判定对错>
  省下：每个会话 <n> KB / 每次任务 <n> KB

## 保留
- <需要判断的条目>：<为什么留>
```

Order 建议 by bytes saved per session, then per task. End with one question in the DOCS.md format: which items to do now (the strongest set as `a`), which go to `docs/backlog.md`, or none.

## 4. Do the items picked

Items that touch the same file or check go into one task through `../new-task/SKILL.md`, with each item's 通过标准 as its acceptance, so the restatement or the clarify interview, the worktree, and verification run as usual.

- **Check first, then delete the prose.** A new check fails on a deliberate violation and passes on the current code; show both. Current code that already violates it is fixed in the same task, or listed as the check's exceptions with one line in `docs/backlog.md`. No existing check is loosened.
- **A new script runs once for real** and its output is the evidence (an app it launches is reached; a fixture it builds is used).
- **A move changes no wording.** Whoever read the old place finds the pointer.
- **Close with the numbers**: rerun `inventory.py` and report bytes per session and per task, before → after.
