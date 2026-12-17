---
name: implement
description: Execute a confirmed task card as an orchestrator - ask once who executes unless the card already says (subagents by default, or yourself, or an agent the user names), decide parallel waves yourself, brief every worker from a generated brief, review diffs, rerun proofs, run the full gates once per integrated wave, and check boxes only on evidence. Use for /implement <task card path or name>, and when clarify hands a confirmed card over in the same session.
disable-model-invocation: true
---

# implement: execute a task card

Document conventions: [../new-task/DOCS.md](../new-task/DOCS.md). Worker contract: [../new-task/WORKER.md](../new-task/WORKER.md).

**You run the program**: plan the waves, brief, review, integrate, check off. A worker writes the code, and when the worker is you, you follow the same contract.

Report to the user in Chinese. Task card edits are Chinese.

## 0. Preconditions

- Locate the card: the path given; a name or slug is matched against `tasks.py` (DOCS.md "Mechanical checks"); with nothing given, the only `进行中` or `阻塞` row. Ask if several match; with none, go to `/clarify`. A row with only a restatement is a small task or a fix: resume it from that file and `git log`, per `../fix/SKILL.md` when the restatement states expected vs. actual, else per `../new-task/SKILL.md` step 3.
- **Do step 2 now**, so everything below reads inside the task worktree `<repo>/.worktrees/<slug>`, never in `<repo>`: the card's `依据` and design written during the task exist only there.
- Run `check-docs.py --card <card>` (DOCS.md "Mechanical checks"). A missing proof or dependency sends the card back to `/clarify`. Fix purely mechanical findings yourself. Don't start until it passes.
- Read the card and every file in `依据`, in the worktree. From its `docs/design/how-to-verify.md` read Gates, Worktree bootstrap, Isolation, and only the features the card touches. **Do not read `docs/archive/`.** If `依据` cites an archived file, stop and report.
- **Reconcile first.** Compare `git log` on `task/<slug>` and on `<trunk>` with the card, in every repo on `Repos:`: commits the card does not account for (the user's own edits, another agent's work, a merge the user did by hand) and uncommitted changes in the worktree are someone's work. Read them, map them to plan steps, check off what they complete once the step's proof passes, and tell the user in the restatement what you found. Never reset, overwrite, or redo them.
- Read `恢复笔记`, `变更记录`, and `git log`. Steps already checked with evidence are authoritative; don't redo them. Still spot-check inherited conclusions against real artifacts.
- A `blocked` card: `恢复笔记` says what the user had to decide. If that is settled, set `Status: active` and continue. If not, ask that one thing.

## 1. Restate and ask once

Post the goal, the unchecked steps, the waves you plan (step 3) with one line of why, and the **always-pause list**:

> **Always pause** for: push, force-push, merge to trunk, deploy, data deletion, writes to a store other people use, external messages, and edits to the card's 目标/验收标准/不做.

**Entered from `clarify` in this session** (the user confirmed the card and answered who executes a moment ago): skip the restatement and the question. Post the waves and the always-pause list in one short message and start. Work from the card and its `依据`, never from the interview: what the interview dropped is not in the card.

Otherwise ask who executes, in the format of DOCS.md "Asking the user", with your recommendation as `a`. Skip the question when the card's `执行者` line or the user's message already says.

- 派子 agent，我审查: the usual recommendation.
- 我自己按顺序做: recommend it for a card of one or two steps, or steps too coupled to hand over.

The user may instead name another agent, for all steps or some (`a，前端交给 codex`): use it only when it is installed on this machine, and you review its work like a subagent's. Record the answer on the card's `执行者` line. A confirmed card authorizes work through verification, so **after this answer, ask the user about nothing outside the always-pause list.**

## 2. Worktree and branch

Reuse or create `<repo>/.worktrees/<slug>` on branch `task/<slug>` per [../new-task/DOCS.md](../new-task/DOCS.md) "Worktree isolation" (if the card was placed in `<repo>/docs/tasks/`, move it into the worktree first, leaving `<repo>` untouched). Bootstrap it per the same section. Record `Branch: task/<slug>` in the card. Sequential steps, integration, and `verify` run inside `<repo>/.worktrees/<slug>`.

## 3. Plan the waves

A wave is the set of ready steps (all dependencies checked) that run at the same time. Parallelism is your call, made from the card and `how-to-verify.md`, without asking.

Two steps share a wave only when all of these hold:

- Their `可写` sets, and the callers and types each will need to touch, are disjoint. Name the other steps of the wave in each brief's `--note`, so a worker knows whose files to leave alone.
- Neither needs, for its fast proof, a resource Isolation marks as shared.
- An extra worktree is worth its cost: the bootstrap and cold build time and the disk registered in `how-to-verify.md`, against the time the step takes.
- The wave stays within Isolation's `并行上限` and the disk floor.

Everything else runs in sequence inside the task worktree. Coupled steps go to one worker as a chain.

Take the first ready step through steps 4–6 alone before fanning out, so a flawed brief costs one worker.

## 4. Dispatch

- **The brief comes from the script**, so no field is retyped or dropped:

  ```
  python3 <new-task directory>/scripts/brief.py --card <card> --step S2 --align "<existing code to match; the interface this step adds or changes>" --worktree <task or step worktree> [--note "<fix-round issues>"]
  ```

  Save its output to `<repo>/.verify/<slug>/brief-<step>.md` and hand that text over unchanged. Write down the SHA the unit starts from (`git rev-parse HEAD` in its worktree): step 5 reviews `<base>..HEAD` there.
- **One fresh worker per unit.** A fix round or retry goes to a fresh worker in the same worktree, on top of what is there: rerun the script with `--note` carrying the issues and the earlier report. Never reset or squash a branch to start over; review the retry against the same `<base>`.
- **An interface change split over steps** (the card has a later step that deletes the old path): pass `--note "The old <name> stays until S<n> deletes it."` to every step before that one. Without that note, a worker migrates and deletes in its own unit.
- **A parallel step** gets a sibling worktree: `git worktree add <repo>/.worktrees/<slug>-<step> -b task/<slug>-<step> task/<slug>`, bootstrapped like the task worktree.
- **An agent the user named** runs headless from its worktree, in the background, with write access to that worktree and the evidence directory only, and read access to the skills directory that holds WORKER.md. Save its output next to the brief. Wait for it to finish instead of polling.
- **Executing yourself**: read WORKER.md once, then work each step from its brief, rereading the card's `目标`, `不做`, and `变更记录` before every step.

Retry by cause: smaller scope after a context limit; the same brief after a dropped connection; a different model or tool after a tool error. A worker that reports low disk gets its space first: remove merged step worktrees and their build output per [../new-task/STACKS.md](../new-task/STACKS.md), then dispatch again.

## 5. Review each return

1. **Contract**: the report has `Status:`, `Red → green:`, and `Contract changes:` lines. A report without them did not follow WORKER.md: treat it as ISSUES. Judge each contract change against the card: one the card does not call for is sent back, and one that touches 验收标准 goes to the user.
2. **Scope**: `git diff --stat <base>..HEAD` plus `git status --porcelain` in the unit's worktree matches `Changed`. Files beyond `可写` are fine when the unit needs them (callers, types, exports, fixtures, local docs, regenerated files). Send back a change outside the unit's purpose, or split it off into `docs/backlog.md`; a file in another step's `可写` in the same wave; and any edit to the card.
3. **Read the diff** (`git diff <base>..HEAD`), not only the summary.
4. **Rerun the step's fast proof yourself.**
5. On ISSUES or BLOCKED, dispatch a fresh worker with consolidated scope.

## 6. Integrate the wave

- Merge each parallel branch into `task/<slug>` with `--no-ff`, one at a time, inside `<repo>/.worktrees/<slug>`. Workers never merge. Remove each step worktree after its merge.
- **Run the full gates once per parallel wave, after its merges.** Sequential steps rely on their fast proofs and skip this until the done gate.
- **Run every `集成后` proof as soon as its step is in `task/<slug>`**, sequential or parallel, before checking the step off and before any step that depends on it starts. Take the lock when Isolation calls for one (DOCS.md "Shared resources").
- A failure belongs to the step whose files or tests it names. When that is unclear, bisect over the wave's merge commits. The fix goes to a fresh worker.

## 7. Check off and commit

- **Only you edit the card.** Check a box only once its evidence exists, appending `→ <commit SHA or .verify/ path>` to the line. For a parallel step that means after you merged it and its proof passed on the integration branch. Commit card edits on their own (`docs(card): check S2`), batching the steps of one wave.
- One commit per verifiable unit: title `type(scope): imperative subject`, body states why and how it was verified, written per `../unslop/SKILL.md`.
- Revert "might help" changes that don't serve the proof.

## 8. Deviations

| Situation | Action |
|---|---|
| A question answerable by running something | Try it and let the result decide. Don't ask. |
| A `（冲刺）` target out of reach | Keep going while the floor holds and a measured lever remains in scope. Then check the item with the measured result and report where it stuck and what removing that would cost. Don't ask. |
| An issue found along the way that this card does not need | Add it to `docs/backlog.md` with its measured payoff, and mention it in the next report. Don't ask. |
| A reversible technical call (library, approach) that leaves 目标/验收标准/不做 intact | Decide, append a line to `变更记录` (decision, reason, evidence), continue |
| The same kind of deviation twice, or the same step failing two retries | Stop that segment, re-split the plan, record it in `变更记录` |
| Touches 目标/验收标准/不做, the card conflicts with `docs/design`, or the action is on the always-pause list | **Stop.** Explain the conflict, propose a concrete card edit, wait for the user. |
| An existing design is overturned | `../change-design/SKILL.md` |

## 9. When the user speaks mid-run

Requests keep arriving after the card is confirmed. Sort each one and say in one line which kind you took it as:

| The message | Action |
|---|---|
| **A tweak inside the card's scope** (wording, spacing, an icon, a rename, how something already in the card behaves) | Do it now, or queue it behind the running wave when it touches the same files. Append a line to `变更记录`. No question. |
| **Something new** (a feature, a page, another module, a sibling repo) | It changes 目标 or 验收标准, so ask once in the DOCS.md format: add it to this card with a new acceptance item and step, or put it in `docs/backlog.md` for a card of its own. Keep working on the rest while the answer is open. |
| **It contradicts 目标, 验收标准, or 不做** | Stop only the steps it affects, show the card edit you propose, and keep the other steps going while you wait. Say which step waits on what. |
| **"我改了 / 我合并了 / 别的 agent 写好了"** | Reconcile per step 0 before the next step. |
| **A question about progress** | Answer from the card, briefly: steps checked out of total, what is running now, what is blocked and on whom, and where the user can look at it right now. |
| **A request for a preview** | [../new-task/PREVIEW.md](../new-task/PREVIEW.md), on the task branch as it stands. |

Several requests in one message are sorted one by one.

## 10. Pause (user asks, or the session nears its limit)

Stop at an atomic boundary: commit uncommitted work as one `wip:` commit (say so in the body if the tree is broken), release every lock you hold, fill the card's `恢复笔记` (意图 / 已验证 / 当前状态 / 下一步 / 坑), and tell the user the command that resumes it.

## 11. Done gate

All of these must hold before moving on:

- Every plan step is checked with evidence.
- The full `../deslop/SKILL.md` pass (including its comment-review subagent) ran over the integration branch diff and saved its report, and the full gates pass on the final `HEAD` (save the result per DOCS.md "Gate reuse" so verify does not rerun them).
- The tree is clean, and the integration branch is at least one commit ahead of trunk. Merging trunk in is left to Landing, which reruns the gates if trunk moved.
- Every worker you started has an outcome (done, replaced, or absorbed), every step worktree is removed, and every lock you took is released.
- No decision is waiting on the user. If one is, report it as pending, not done.

Then read `../verify/SKILL.md` and run it. Nothing is "done" until verify passes.
