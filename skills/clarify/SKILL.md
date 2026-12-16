---
name: clarify
description: Interview the user about a big request in rounds of lettered multiple-choice questions written as plain text, decide the reversible technical choices yourself and list them as defaults, write terms, design, and decisions into docs/design along the way, and finish with a task card that can be executed without further questions, asking with it who executes and whether to start in this session. Use for /clarify, or when /new-task routes a big task here.
disable-model-invocation: true
---

# clarify: interview and produce a task card

Document conventions: [../new-task/DOCS.md](../new-task/DOCS.md).

**Aim**: once the card is confirmed, it is carried to verification without coming back to the user, in this session or a new one.

Talk to the user in Chinese. All documents you write are Chinese.

## 1. Ground yourself first

Read the relevant parts of `docs/design/`, `how-to-verify.md`, and the code. **Finding facts is your job, never the user's.** Dispatch a subagent for expensive lookups, but don't block on it: only the questions that depend on its result wait; ask the rest now.

## 2. Interview in rounds

Open the first reply with two or three sentences: the goal as you understand it, and what you take to be out of scope. A wrong reading is cheapest to correct here.

Treat what must be decided as a **design tree**: every decision branches into the decisions that hang off it. The **frontier** is every decision whose prerequisites are settled. Each round, sort the frontier three ways and write the round in the format of DOCS.md "Asking the user":

- **Ask** what only the user can answer, and what would change 目标/验收标准/不做. At most 5 a round, most consequential first; the rest of the frontier waits for the next round.
- **Decide** every reversible technical choice yourself and list it under `默认决定`.
- **Look up** every fact.

After each reply, recompute the frontier and write the next round. The interview ends when the frontier holds nothing left to ask.

While interviewing, also:

- **Align terms**: when the user's wording conflicts with `glossary.md` or is fuzzy, call it out on the spot and propose one canonical term.
- **Stress-test with scenarios**: invent concrete edge cases that force the boundaries between concepts into the open.
- **Cross-check the code**: when the user's account contradicts the code, say so immediately.

A question that can only be settled by seeing something (interaction feel, a visual result, a timing) is asked like any other, with an extra option `先出预览再定`. Build the preview per [../new-task/PREVIEW.md](../new-task/PREVIEW.md) only when the user picks that option or asks for one.

Acceptance criteria with their proofs, 不做, and test seams are yours to propose. The user settles them by confirming the card in step 4.

## 3. Write docs inside the task worktree as you go

Before writing the first file, create or reuse `<repo>/.worktrees/<slug>` on `task/<slug>` per [../new-task/DOCS.md](../new-task/DOCS.md) "Worktree isolation" (in `<repo>` while `HEAD` has no commits), skipping the bootstrap: nothing runs until `implement`. Write the card skeleton first (the header with `Status: active`, and `## 目标`), so other sessions see the interview in `tasks.py`. Write all doc changes below inside that worktree so `<repo>`'s `docs/design/` stays truthful to `<trunk>`:

- Term resolved → update `docs/design/glossary.md`.
- A piece of design settled → write it, in present tense, to `docs/design/<topic>.md`.
- A trade-off meeting all three criteria → decision record.
- A new conclusion overturns something already in `docs/design/` → handle the old doc per step 3 of `../change-design/SKILL.md` inside the worktree.

In prototype mode, write none of these files and create no worktree yet. Settled design goes into the card in step 4.

## 4. Produce the task card

Write `docs/tasks/YYYY-MM-DD-<slug>.md` inside `<repo>/.worktrees/<slug>` (or `<repo>` when `HEAD` has no commits yet; in prototype mode, `<repo>/.verify/<slug>/card.md`) from the DOCS.md template:

- **验收标准**: every item carries `证明：<command or path> → <expected>`, proven on the real user surface. Green unit tests alone don't count. Every name, number, unit, version, and "don't" the user gave during the interview appears, as given, in 目标, 验收标准, or 不做.
- **测试切入点**: the public interface each behavior is tested through, highest seam first, existing seams over new ones, with what it catches and what it misses.
- **计划**: vertical slices, each verifiable on its own and small enough for one fresh worker. Every step states `依赖 / 可写 / 证明`.
  - A step's proof comes from the fast tier of `how-to-verify.md` Gates: one test file or filter, or a type check. A proof that needs the running app, a browser, or a shared resource starts with `集成后：`.
  - An interface change migrates every caller and deletes the old path inside one step. When the change is too wide for one worker, the old path may live between steps: name, in the step that introduces the new interface, the later step that deletes the old one, proven by a search that finds no remaining use. `implement` tells each worker in between.
  - A compatibility path survives the task only when 验收标准 names who needs it.
- **共享资源**: the resources from `how-to-verify.md` Isolation the task will occupy, and which steps occupy them; `无` when none. `执行者` (header) records who does which steps when the user has said, else `开工时问`.
- **依据**: the `docs/design` files written or used.

Run `check-docs.py --root <the worktree>` (prototype mode: `--card <card>`; see DOCS.md "Mechanical checks") and fix what it reports. Then show the user the full card, followed by the `默认决定` that shaped it, and close the same message with one question in the DOCS.md format, so a single reply both confirms the card and says how it gets built:

```
**谁来执行**
回字母 = 确认任务卡并开工；要改卡直接说。
- a. 当前会话开工，派子 agent，我审查（推荐）
- b. 当前会话开工，我自己按顺序做
- c. 先不开工，给你命令，另开会话再跑
要交给别的 agent，回字母时点名即可，如“a，前端交给 codex”。
```

For a card of one or two steps, swap the first two options so that `a` stays your recommendation. A named agent is used only when it is installed on this machine. When the user has already said who executes, ask only this session or a new one. **Wait for the reply.** Revise the card until it is confirmed, record the answer on its `执行者` line (the new-session option leaves `开工时问`), then commit the confirmed docs and card on `task/<slug>` inside the worktree (in prototype mode there is nothing to commit).

## 5. Hand off

Tell the user (in Chinese):

- Which docs were written, changed, or archived (inside `.worktrees/<slug>`).
- **Confirming the card authorizes carrying it all the way through verification.** Work pauses only to touch 目标/验收标准/不做 or for an irreversible action.

Then:

- **Start in this session**: read `../implement/SKILL.md` and carry on.
- **A new session**: print the command for the new session, alone in a code block so it can be copied, and stop:

```
/implement <absolute card path>
```

Write no implementation code before the user confirms.
