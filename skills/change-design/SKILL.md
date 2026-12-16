---
name: change-design
description: Use when the user overturns or changes an already settled design, decision, or task card item (e.g. "改成 X 吧", "不用 Y 了", "换个方案", "switch to X", "drop Y"). Docs first, then code - update current design, archive the old one, rewrite the task card, and list code still following the old design. Use for /change-design, or automatically when a design is overturned mid-conversation.
---

# change-design: change course

Document conventions: [../new-task/DOCS.md](../new-task/DOCS.md).

**Aim**: afterwards, the current area (`docs/design/` and the active task card) holds only the new design, so any later agent reading any file gets the new answer.

**Where to write**: inside a task's worktree, never in `<repo>`. Find the owner with `tasks.py` (DOCS.md "Mechanical checks"):

- **A task owns the design**: its card is the one being changed, or its worktree holds the design file, or its `依据` cites it. Write in that task's worktree, whether or not this session started it. Unless this session is the one running that task, a worktree with uncommitted changes or a held lock means another window is running it: tell the user to say this there, and stop.
- **The design is on trunk and no open task cites it**: the change is a task of its own. Set up `<repo>/.worktrees/<slug>` per DOCS.md "Worktree isolation" before the first edit.

Report to the user in Chinese. All doc edits are Chinese.

## 1. Restate the change

One sentence: **what the new decision is, what it replaces, and why.** If the reason is unclear, ask; the reason goes into the docs.

## 2. Find everything carrying the old design

Search with the old design's keywords (module names, type names, approach names):

- `docs/design/`: design files, decision records, glossary
- active and blocked cards, in every location DOCS.md "Worktree isolation" lists
- `AGENTS.md`, `CLAUDE.md`, README, and other guidance docs
- code and comments

List every hit. A hit inside another task's worktree is not yours to edit, because another window may be working there. Name it under `其他任务` in the report.

## 3. Docs first

| Target | How |
|---|---|
| `docs/design/<topic>.md` | Partly stale: rewrite in place to the new design, present tense, no "原来…现在…". Wholly stale: move to `docs/archive/design/<topic>.md` with the banner and start a new file (or none if dropped) |
| Decision records | Write a new record; move the old one to `docs/archive/decisions/` with the banner linking the new one |
| `glossary.md` | Update definitions; move deprecated words into the term's `_不要说_` line |
| Active task card | Rewrite affected `计划`; steps already done under the old design get revert or migration steps. Append a line to `变更记录`. `目标`, `验收标准`, and `不做` are rewritten only after the user confirms them (below) |
| Other guidance docs | Correct in place |

Archive paths and banner format: DOCS.md "Archiving". Sweep `docs/design/`, active `docs/tasks/`, and `AGENTS.md` so no link in the current area points to `docs/archive/`. **Never leave old and new versions side by side in the current area.**

New plan steps also state `依赖 / 可写 / 证明`. **When 目标, 验收标准, or 不做 must change**, write nothing yet: show the proposed sections in the reply, tell running workers to stop at their next boundary, and wait. Write the card and the design once the user confirms; evidence for criteria that changed no longer counts.

Run `check-docs.py --root <the worktree>` (DOCS.md "Mechanical checks"), fix what it reports, and commit the doc changes before touching code.

In prototype mode there is no `docs/`. Update the card (in the conversation, or `<repo>/.verify/<slug>/card.md`) and state which earlier conclusions are void.

## 4. Then code

- **Inside a task**: small, well-bounded changes are done now and verified with the task. Large ones become plan steps on its card, carried on by `../implement/SKILL.md`.
- **A change of its own** (no task owned the design):
  - No code follows the old design: verify the docs with `check-docs.py`, then land the worktree per DOCS.md "Worktree isolation", Landing.
  - A small code change follows: post the restatement of `../new-task/SKILL.md` step 3, wait for the ok, then do it in this worktree and verify.
  - A large one: continue in `../clarify/SKILL.md` in this worktree to produce a card.
  - The user wants only the docs now and the code later: commit the docs on `task/<slug>`, do not land them (trunk's docs would then describe code that is not there), and add a line to `docs/backlog.md` in that worktree pointing to the branch.

## 5. Report

```
**改道**：<新决定> 取代 <旧决定>，原因：<…>
**文档**：改写 <…>；归档 <…>；新增 <…>
**任务卡**：<改了哪些部分>
**代码残留**：<已修 / 已列入计划 / 无>
**其他任务**：<别的 worktree 里受影响、但没有改的任务卡 / 无>
```

Then resume the flow that was running, if any.
