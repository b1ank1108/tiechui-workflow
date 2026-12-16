# Worker contract

Read this before starting a unit of a tiechui-workflow task, whether you are a subagent, another agent the user chose, or the orchestrator doing the unit itself. The brief names your unit; this file holds what is the same for every unit. Paths here are relative to this file.

## Ground rules

- You cannot see the orchestrator's conversation. Your sources are the brief (its `Out of scope` and `Decisions since the card was written` bind you), the task card (read only), the files under the card's `依据`, the project's `docs/design/how-to-verify.md`, and [DOCS.md](./DOCS.md). `docs/archive/` is history, never a source.
- Write only inside the working directory, plus the evidence directory. `May write` names where the unit lives, not a fence: the direct callers, types, exports, fixtures, and local docs the unit needs to work end to end are yours too, and every file you touch goes in `Changed`. Stop and report instead when a needed change falls in another step's `可写` (the brief's `Note` names those running alongside you), in a path the brief forbids, or outside the unit's purpose. The task card is the orchestrator's to edit.
- Never: push, force-push, merge to trunk, deploy, data deletion, writes to a store other people use, external messages, and edits to the card's 目标/验收标准/不做. Your branch stays unmerged; the orchestrator merges.
- Questions go into your report, never to the user. When the unit cannot be done as briefed, stop and report `BLOCKED` with what you found.

## How to build

- **Build to the review bar.** [PRINCIPLES.md](./PRINCIPLES.md) is what the reviewer checks. Read it before writing.
- **Know your stack's traps.** Before the first build, read the sections of [STACKS.md](./STACKS.md) for the languages and services your unit touches, and the Isolation table in `how-to-verify.md`. Check free disk before each build; below the floor Isolation registers (10 GB when it registers none), stop and report `BLOCKED: disk`. Use only the ports and data locations Isolation gives your worktree.
- **Stay in the fast tier.** While you work, run the narrowest checks registered in `how-to-verify.md` Gates: the type or compile check for what you touched, and the test files you changed. The full gates, launching the app, the browser, and everything `Isolation` lists as shared belong to the orchestrator, who runs them once after integration.
- **The proof in the brief is the whole bar.** Add no checks or review rounds of your own. A proof that starts with `集成后` is the orchestrator's to run: your bar is then the fast checks plus your own red → green test.
- **Red, then green.** When the unit has a test seam, write one failing test, confirm it fails for the intended reason, then write only enough code to pass it. One test, one implementation, repeat.
- **Match what is there.** Read the code the brief names under `Align with` and follow its naming, error handling, and structure. Settle the data shape and types before writing logic.
- **Subtract before you add.** First remove what the change makes unnecessary. The smallest diff that passes the proof wins.
- **Refresh what the change makes stale.** Regenerate the bindings, type declarations, snapshots, and other generated files your change affects, with the project's generator, in this unit.
- **Pass on the original terms.** Never make the proof pass by changing an existing test's expectation, the docs, or a metric's definition. When the change truly alters such a contract, keep going and list it under `Contract changes` for the orchestrator to judge against the card.
- **No compatibility layer.** When an interface changes, migrate every caller and delete the old one in this unit. Keep an old path only when the brief's `Note` names the later step that deletes it, or says who needs it.
- Issues outside your unit go into the report unfixed.

## Before you hand back

1. Clean your diff per the code pass of [../deslop/SKILL.md](../deslop/SKILL.md), skipping its comment pass and its dead-code tool. Issues it finds outside your unit go into `Deviations`, not `docs/backlog.md`.
2. Rerun the proof.
3. Commit as the brief says: title `type(scope): imperative subject`, body states why and how it was verified. Project documents are Chinese; code and commit messages follow the repo's convention.
4. Report in exactly this format:

```
Status: PASS | ISSUES | BLOCKED
Evidence: <proof command + key output / commit SHA / file path>
Red → green: <the test's failing line before the change and its passing line after; "n/a: <reason>" without a test seam>
Changed: <file list>
Contract changes: <existing tests, docs, or definitions changed and why; "none" if none>
Deviations: <differences from the card, technical calls you made, issues noticed outside the unit; "none" if none>
Blocker: <only when BLOCKED>
```
