---
name: verify
description: Use when the user asks to review or accept work - a task branch, a worktree, a diff, or recent commits (e.g. "review 一下", "看看能否合并", "验收一下", "review this branch") - and at the end of new-task, implement, and fix. Runs the full gates once, a clean-diff check, and change-matched real checks; adds metrics, an independent read-only review, and a blast-radius proof on risk signals or on request; proves each acceptance criterion with evidence, then archives the task card and asks before landing. Use for /verify.
---

# verify: close-out verification

Document conventions: [../new-task/DOCS.md](../new-task/DOCS.md).

The report to the user and every doc edit are Chinese.

## 1. Establish the basis

- **Mode.** A run at the end of `new-task`, `implement`, or `fix` is a **close-out**: it may fix, sync docs, commit, and land. A run the user asked for is a **requested review**, which starts at "Review on request" below.
- Acceptance basis: the card's `验收标准` and `不做` for big tasks; `<repo>/.verify/<slug>/restatement.md` for small tasks and fixes. If none exists, ask the user what done means first.
- **The change** is one set, used by every check, count, and reviewer below: `git diff $(git merge-base <trunk> HEAD)` (committed and uncommitted together) plus the contents of untracked files from `git ls-files --others --exclude-standard`. Save it to `<repo>/.verify/<slug>/change.diff` and hand reviewers that path.
- Read `docs/design/how-to-verify.md` in the checkout under review: Gates, Isolation, Cleanup, and only the features the change touches. If the file is missing, generate a static draft from [../new-task/HOW-TO-VERIFY.md](../new-task/HOW-TO-VERIFY.md) first without running unrelated features. In prototype mode, skip writing the file and work out the commands in conversation.

## Review on request

The user asking is itself a risk signal, so step 3 always runs. **A requested review only reports**: it runs no deslop, edits no code or docs, writes no `how-to-verify.md` draft, and commits nothing; the record goes to the evidence directory. It runs step 1's basis and change bullets, then steps 2, 3, 6, and 7; steps 4 and 5 are skipped, and the verdict asks what to fix. Evidence still goes to `<repo>/.verify/<slug>/`; with no card, the slug is `review-<branch or short SHA>`.

- **A task branch or worktree** (`review 一下 task/x，没问题就合并`): work in its worktree, creating and bootstrapping `<repo>/.worktrees/<slug>` for the branch when it has none. The basis is its card. "没问题就合并" is the approval Landing asks for: when the verdict is verified with no ⚠️, check off the card's 验收标准 with their evidence, commit that on the branch, and run step 8 without asking again. Any other verdict ends with the report.
- **Changes with no card** (the user's own edits, someone's PR): verify in the checkout you are in. The basis is what the user says the change is for; ask when they have not said. Skip step 8.
- **A commit range** (`review 近一周的提交`): there is nothing to accept, so only the review in step 3 runs. Split the range by area (the areas the user names, else top-level modules; at most 4) and dispatch one reviewer per area with `Diff: git diff <from>..<to> -- <paths>` and `Basis: none. Look for bugs and behavior regressions; prove each with a command that shows it where you can. Standards findings only for a pattern copied in two or more places.` Recheck the findings, running each reproduction yourself; a finding you cannot reproduce or pin to a line is dropped. Report them by area. When the same kind of finding shows up in several places, say so and suggest `/garden` to turn it into a check. Then ask whether to fix them now or record them in `docs/backlog.md`.

## 2. Always: mechanical checks

1. **Gates**: run the full tier registered in Gates, once, under the locks Isolation names for them. Paste exit codes and summaries. If `<repo>/.verify/<slug>/gates-<short SHA of HEAD>.txt` exists and the tree is clean, cite it instead of rerunning (DOCS.md "Gate reuse").
2. **Clean diff**: when `<repo>/.verify/<slug>/deslop-<short SHA of HEAD>.txt` exists and the tree is clean, cite it. Otherwise read the change against the slop table in `../deslop/SKILL.md`; in a close-out, any hit means running deslop now and rerunning the gates. Then two counts:
   - Compatibility markers: `grep -nE '^\+.*(legacy|deprecated|compat|fallback|shim|兼容|旧版|向后)' <repo>/.verify/<slug>/change.diff`. Read each hit: a real compatibility path (an alias, forwarding wrapper, dual read, or fallback to old behavior) needs a consumer named in the card, or it is a finding. Words that merely match (a locale fallback, a test named after the old format) are not.
   - Size: `git diff --shortstat $(git merge-base <trunk> HEAD)`. Against `预计改动` when the restatement has one, several times over means naming what grew and why; otherwise just report it.
3. **Real check (matched to the change)**:
   - CLI change: run the real command.
   - UI, desktop, or service change: follow `how-to-verify.md` (`launch → doctor → drive`) for **only the affected features**. Give the instance its own port and data location per Isolation, take the lock for any resource Isolation marks as shared (DOCS.md "Shared resources"), and never kill another session's running instance.
   - Parser, migration, storage, or library change: run against real inputs and read back written state without booting an unrelated UI.

   Execute every acceptance criterion's proof for real, launching the app once and driving all affected features in that one run. Do not build ad-hoc fake servers outside existing production boundaries; when an external precondition is missing, record it under `未验证及原因` and `how-to-verify.md`. Save action, end state, and side-effect evidence to `<repo>/.verify/<task slug>/`. Clean up only processes you started, release your locks, then confirm the evidence survived.

## 3. On risk signals: judgment checks

**Risk signals** (judged by risk, not line count):

- A function signature, module boundary, or public API changed
- Shared state, concurrency, persistence, auth, or data migration touched
- A design decision was involved, or the card's `变更记录` has deviations
- The implementer was unsure, or the user asked "确定吗" / "are you sure"
- It is a big task

If any fires, do all three:

- **Metrics**: run the registered complexity, duplication, and dead-code tools on the changed files only. The baseline is the same files at the merge base, exported without a checkout by `baseline.py --trunk <trunk> --out <repo>/.verify/<slug>/base <files>` (DOCS.md "Mechanical checks"). Files it reports as `new` have no baseline: every violation in them counts as new. Coverage and mutation testing run only when 验收标准 names them. A new violation inside a function the change touched goes on the fix list; anything else is reported, not failed. A tool that cannot run is marked `不可用：<原因>` in `how-to-verify.md` (close-out only) so later runs skip it.
- **Independent review**: dispatch one fresh-context subagent, read-only, with exactly this brief:

  ```
  Read <absolute path to new-task/REVIEW.md> before anything else. It is the contract for this review.
  Working directory: <absolute path>
  Diff: <repo>/.verify/<slug>/change.diff
  Basis: <absolute path of the card, or the restatement pasted in full>
  Evidence directory: <repo>/.verify/<slug>/
  ```

  Add nothing: no summary of what was built, no list of what you suspect. A reviewer handed a hypothesis returns it confirmed.

  When it returns, a report without a `Status:` line did not follow the contract: dispatch once more. Recheck every finding yourself by rerunning its command or reading its line. Keep what holds; drop the rest and state how many were dropped and why.
- **Blast radius**: name the behavior that existed before and could now break, and the evidence it still holds: an existing test or acceptance proof that covers it, else a script you run. Not reasoning. When the change touches no existing behavior, write `无：<原因>`.

## 4. Fix (close-out only)

Any ❌ or kept finding from steps 2–3 goes to one fresh worker before anything is written to docs:

- Write the brief with `brief.py` (DOCS.md "Mechanical checks") for the step the findings belong to, with `--worktree` set to this checkout, `--align` naming the code the fix must match, and `--note` carrying the findings, each with its `file:line` and proof. With no card, write the same fields by hand: working directory, branch, `May write` (the files the findings name plus their tests), the basis, the proof to rerun, the evidence directory.
- Rerun the gates and only the proofs and real checks the fix touched. The fix goes back to a reviewer only when it trips a risk signal itself.
- After two rounds that still leave a finding, stop fixing and carry what remains into the verdict.

## 5. Doc consistency (close-out only)

- Did the change alter facts written in `docs/design/`? Update them in present tense.
- Did the change remove a feature or wholly replace an existing design or decision? Archive obsolete `docs/design/<topic>.md` files to `docs/archive/design/` and obsolete `docs/design/decisions/NNNN-slug.md` files to `docs/archive/decisions/` per [../new-task/DOCS.md](../new-task/DOCS.md) "Archiving".
- If there is a task card, check off each proven `验收标准` item on it with its evidence (`→ <commit SHA or .verify/ path>`).
- Run `check-docs.py --root <this checkout>` (prototype mode with a card: `--card <card>`; see DOCS.md "Mechanical checks") and fix every finding. Then check by reading that code carries no traces of archived designs.
- Were design conclusions settled in conversation but never written down? Write them to `docs/design/`.
- Update `how-to-verify.md` only where this run learned something: a command that was wrong or missing, a gotcha, an Isolation row, a duration or size still marked `待实测`, a baseline still `待首次验证实测`, an entry for a deleted feature. Remove the top `草稿` line once gates and at least one real check have passed. Leave measured values alone: the record of each run stays in `<repo>/.verify/`, so parallel tasks do not conflict on the same rows.
- Append issues noticed along the way that are outside this task to `docs/backlog.md`.
- Commit these doc changes on the task branch, card or not, so Landing carries them.

## 6. Lessons

Look over this task's `变更记录`, fix rounds, reverted attempts, and the user's corrections. A mistake of the same kind that happened **twice or more** is a class. For each class, name the highest layer that would have stopped it: a type, a lint or CI check, a test, a line in PRINCIPLES or `how-to-verify.md`, and last a rule in `AGENTS.md`. Gotchas and commands go into `how-to-verify.md` now. Every other proposal goes into the report for the user's ok and into `docs/backlog.md`. With no class, write `无`.

## 7. Verdict

Label every conclusion **实测 / 推断 / 猜测** (measured / inferred / guess). Never hand the user a check you could run yourself.

Write two things, both in Chinese:

**The record**, `<repo>/.verify/<slug>/report.md`, complete: every acceptance criterion with its evidence; gate commands and exit codes; change size against the estimate and the compatibility-marker hits; the deslop counts; metrics `baseline → after`; review findings kept and dropped (with why) and fix rounds; what was not verified; doc sync and `check-docs`; lessons. It is what a later session or a dispute reads.

**The reply** to the user carries only what changes what they do next:

```
## 结论：verified | not verified | blocked

## 验收
- ✅ A1 <标准>：<决定性证据，一行>（实测）
  你来看：<界面改动必填：地址或入口 → 点哪里 → 应该看到什么；截图路径>
- ❌ / ⚠️ A2 <标准>：<缺什么、影响什么、下一步谁做什么>

<only when non-empty, each as its own short section:>
## 没验证到的    <item, why, what it means for using the result, how to close it>
## 审查发现      <kept findings still open, with file:line>
## 建议          <lessons that need the user's ok>

完整记录：<repo>/.verify/<slug>/report.md
```

Leave out of the reply what was routine and went right: passing gates, counts, zero findings, docs synced, nothing to learn. They live in the record.

- **A change the user can see gets a `你来看` line** under its criterion: where to open it, what to do, what should appear, and the screenshot you saved. When the instance you drove is still running, say so and give its address; otherwise give the one command that starts it. Criteria with nothing to look at (a refactor, a script, an API) skip the line.
- **Green unit tests ≠ verified.** Gates and change-matched real checks both need evidence. "It compiles", self-reports, and wrong-interface results don't count.
- Any ❌ or kept finding left after step 4: the verdict is not verified. On a requested review, end the reply with one question in the DOCS.md format: fix them now in a task worktree, record them in `docs/backlog.md`, or leave them.
- Only ⚠️ left: the user decides.

## 8. Close

- Close-out, or a requested review the user already approved merging: confirm every item on the card is checked, set its `Status` to `done`, move it to `docs/archive/tasks/` (a prototype-mode card stays at `<repo>/.verify/<slug>/card.md`), and commit on `task/<slug>`.
- Land it per DOCS.md "Worktree isolation", Landing: bring `task/<slug>` up to date with `<trunk>` first and rerun the gates if trunk had moved, then ask the user whether to merge now (or open a PR), and only after approval merge, remove the worktree, and delete the branch. A user who already said "没问题就合并" has given that approval.
- Before landing, the worktree is clean: everything steps 4–5 wrote is committed.
- If a PR is needed (the repo has a remote and the user asks), write the body in about 40 lines: `## Why` (opens with the goal) / `## What changed` / `## Scope` (against 不做) / `## Blast Radius` / `## Verification` (one line per acceptance criterion with its evidence). **Never merge to trunk, push, or open a PR without the user's approval.**
