---
name: new-task
description: Entry point of tiechui-workflow. Takes a request and routes it - a question gets a read-only answer; a request for a preview gets one built fast with no test steps; a backlog request gets triaged into task cards; a review request goes to verify; a small task is restated, waits for the user's ok, then runs in an isolated worktree through verification; a big task goes to clarify; a bug to fix; an overturned design to change-design; a continued task card to implement. Use for /new-task.
disable-model-invocation: true
---

# new-task: entry point

Every other skill in this workflow lives in a sibling directory: `../<name>/SKILL.md`. Shared references live next to this file: [DOCS.md](./DOCS.md) (document conventions; **read it before starting**), [WORKER.md](./WORKER.md), [PRINCIPLES.md](./PRINCIPLES.md), [REVIEW.md](./REVIEW.md), [PREVIEW.md](./PREVIEW.md), [BACKLOG.md](./BACKLOG.md), [STACKS.md](./STACKS.md), [HOW-TO-VERIFY.md](./HOW-TO-VERIFY.md).

Reply to the user in Chinese. Every question to the user follows DOCS.md "Asking the user".

## 1. Look at the current state

A question or a preview request goes straight to its row in step 2, reading only what it needs. Everything else:

- Decide whether this is prototype mode (see DOCS.md).
- Run `tasks.py --root <repo> --trunk <trunk>` (DOCS.md "Mechanical checks"). Name in one line every row besides the one this request is about, so unfinished work stays visible; `待合并` rows hold verified work that is not on trunk yet.
- Outside prototype mode, run `check-docs.py --root <repo> --rules`. When it reports the rules block as out of date, say so in one line with the fix (`/setup-workflow`) and carry on.
- Read `docs/design/glossary.md` and the design files relevant to the request, and from `how-to-verify.md` read Gates, Isolation, and the features the request touches. When the request is about a task in the listing, read these in that task's worktree. **Do not read `docs/archive/`.**

## 2. Route

Take the first row that matches:

| Situation | Go to |
|---|---|
| A question, or a request to investigate or explain, that changes no file | Answer it from the code and docs, read-only, with `file:line` references. No restatement, no worktree. |
| The request overturns or modifies something already settled in `docs/design/` or in the card or design of any open task in the listing | `../change-design/SKILL.md` |
| The request continues a task in the listing | `../implement/SKILL.md` |
| The user drops a task | DOCS.md "Worktree isolation", Abandoning |
| A defect report: should do X, does Y | `../fix/SKILL.md` |
| A request to review or accept a branch, a worktree, or recent commits | `../verify/SKILL.md`, "Review on request" |
| A request to tidy the backlog or pick work from it | [BACKLOG.md](./BACKLOG.md) |
| The user asks for a preview (给我预览, 出几版我挑, 先看看效果) | [PREVIEW.md](./PREVIEW.md). Never offer one unasked. |
| **Big task**: needs new design decisions / spans modules / won't fit in one session / the user hasn't thought it through | Say why you judged it big, then `../clarify/SKILL.md` |
| Anything else | Small task, step 3 |

When unsure about size, treat it as big and say why; the user can overrule in one sentence.

## 3. Small task

Post this restatement (in Chinese) and **wait for the user's ok before creating a worktree or touching any file**:

```
**目标**：<the problem the user is solving, in your own words>
**验收**：<what done looks like and how it will be proven>
**不做**：<what you will not touch>
**预计改动**：<the smallest change, where, and roughly how many lines>
**执行**：<who builds it, see below>

回 ok 开工。
```

Carry over every name, number, unit, version, and "don't" the user gave, word for word, into 目标, 验收, or 不做; a dropped detail is the most common reason a finished task gets redone.

**执行**: when the change splits into two or more parts whose files do not overlap, write `a. 派子 agent 并行（<part>；<part>），我审查（推荐）  b. 我自己做`; otherwise `我自己做`. A bare ok takes `a`. A named agent (`ok，交给 codex`) is used only when it is installed on this machine.

A refactor's 验收 is unchanged behavior: name the test that pins the current behavior, and write that test first when none exists.

Once the user confirms (confirming authorizes running through verification):

1. Write the confirmed restatement to `<repo>/.verify/<slug>/restatement.md`. Set up and bootstrap `<repo>/.worktrees/<slug>` on branch `task/<slug>` per [DOCS.md](./DOCS.md) "Worktree isolation", and do all edits, tests, and commits inside that worktree.
2. Build what the restatement covers, nothing more; note issues you notice along the way and report them at the end.
   - **Yourself**: per [WORKER.md](./WORKER.md) "How to build", with the restatement as your brief.
   - **Subagents or a named agent**: one worker per part, each in a sibling worktree `<repo>/.worktrees/<slug>-<n>` on `task/<slug>-<n>` from `task/<slug>`. Its brief opens with `Read <absolute path of WORKER.md> before anything else.`, then gives the restatement file, the part, the files it may write, the other parts running alongside, and the proof. Review and merge each return as `../implement/SKILL.md` steps 5–6 describe; workers never merge.
3. Before committing, read `../deslop/SKILL.md`, clean the diff, and commit on `task/<slug>`.
4. When done, read `../verify/SKILL.md` and run it inside the worktree, with the restatement file as the acceptance basis. Verification depth follows risk signals, not line counts.

If it turns out mid-way to be a big task (a design decision is needed, or the change clearly outgrows the estimate), stop, explain, and suggest `/clarify`.
