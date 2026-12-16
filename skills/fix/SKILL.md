---
name: fix
description: Fix a bug - reproduce on the same surface, bisect to the root cause, make the smallest fix, and prove it with the same reproduction going fail to pass. No product code changes without a reproduction. Use for /fix, or when /new-task identifies a defect.
disable-model-invocation: true
---

# fix: fix a bug

Document conventions: [../new-task/DOCS.md](../new-task/DOCS.md). Quality bar for the test and the fix: [../new-task/PRINCIPLES.md](../new-task/PRINCIPLES.md).

Talk to the user in Chinese.

## 1. State the problem and confirm

Post (Chinese): **expected vs. actual** (on which interface, under what conditions), out of scope (`不做`), and how you plan to reproduce it. End with `回 ok 开工` and wait for the user's ok before creating a worktree or running invasive checks (skip waiting only when already authorized inside `/implement`).

Once confirmed, write the restatement to `<repo>/.verify/<slug>/restatement.md`, then set up `<repo>/.worktrees/<slug>` on `task/<slug>` per [../new-task/DOCS.md](../new-task/DOCS.md) "Worktree isolation" and do all reproduction, edits, commits, and verification inside that worktree. Inside `/implement`, stay in the running task's worktree instead of creating another.

## 2. Reproduce

- Reproduce it yourself on **the same surface** the user reported, using Drive from `docs/design/how-to-verify.md`.
- If it won't reproduce, synthesize the trigger or add logging. If it still won't, tell the user what you tried and ask for more. **No reproduction, no product code changes.**
- Pin the reproduction: if a test is cheap, write a failing test, confirm it **fails for the intended reason**, and commit it alone as `test: reproduce <bug>`. Otherwise write a rerunnable script under `<repo>/.verify/<slug>/`.

## 3. Find the root cause

- List candidate hypotheses. Each round, pick the cut that eliminates the most, and rule things out with runtime evidence, not guesses. Use `git bisect` when useful.
- Keep asking why until you can state the **mechanism**. Then decide whether the triggering state is legal: if legal, the crashing code is wrong; if not, find what produced that state.
- Guards, retries, swallowed errors, and clamps that hide the problem are **not fixes**.
- Search for **sibling instances** of the same pattern and handle them too.

## 4. Fix

- Make the smallest change that addresses the root cause. Revert everything that evidence refuted.
- After two failures resting on the same premise, stop: write the premise as one sentence and verify it before attempting another fix.

## 5. Prove

- The same reproduction: **fails before, passes after**. Paste both raw outputs.
- When the bug broke a general rule rather than one input (an ordering, a range, a round trip, an idempotent call, a count that must balance) and the stack has a property-testing library, also write the rule as a property test over generated inputs. It must fail on the code before the fix and pass after; show both runs.
- If the fact took deep digging to establish, propose a cheap always-on signal (log, assertion, doctor item) so it is visible next time.

## 6. Commit

Clean the fix diff per `../deslop/SKILL.md`, rerun the reproduction, and commit `fix: <root cause>`.

## 7. Close out

Read `../verify/SKILL.md` and run it, with the restatement file and the reproduction as the acceptance basis. In the reply (Chinese): what broke, root cause, the fix, raw fail → pass output.
