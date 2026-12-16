---
name: deslop
description: Clean AI slop out of the current diff before committing - narrating comments, commented-out code, unsupported guards, compatibility paths nobody asked for, unused code, debug leftovers, speculative abstractions, unrelated edits - and have a fresh-context reviewer purge comments. Only touches the diff. Use for /deslop, and once over the whole task diff before verify in new-task, implement, and fix.
disable-model-invocation: true
---

# deslop: clean the diff

Document conventions: [../new-task/DOCS.md](../new-task/DOCS.md).

Cleanup is not optional polish: padded diffs read as unfinished, and the extra code is where the next bug hides.

Report to the user in Chinese.

## Scope

The caller's files or diff. Otherwise `git diff <trunk>...HEAD` plus uncommitted changes. **Never touch code outside the diff.** Outside problems go to `docs/backlog.md`.

## 1. Code pass (you)

Walk every hunk and remove or fix:

| Slop | Fix |
|---|---|
| Narrating comments that restate the code ("// loop over users", "// call the API") | Delete |
| Commented-out code | Delete; git has history |
| Guards, null checks, try/catch, retries, fallbacks with no evidence the case can happen | Delete. If the case can happen, handle it where the state is produced |
| Compatibility paths the task names no consumer for: aliases, forwarding wrappers, dual reads, fallbacks to the old behavior | Migrate the remaining callers, then delete |
| Unused branches, feature flags that are always on or off | Delete |
| Unused imports, parameters, variables, exports, helpers | Delete |
| Debug leftovers: print/console.log, TODOs without an owner, temporary files | Delete |
| Abstractions, options, or parameters the task didn't ask for; single-caller wrappers | Inline or delete |
| Edits unrelated to the task (drive-by renames, reformatting, refactors) | Revert; note them in `docs/backlog.md` |
| Duplicated blocks introduced by the diff | Extract once, call from both |
| Suppressions (`eslint-disable`, `@ts-ignore`, `# type: ignore`, `#[allow]`, `// nolint`) | Fix the cause. Keep only if the rule is style-only or demonstrably wrong here |

Run the registered dead-code tool from `docs/design/how-to-verify.md` on the changed files if one exists.

## 2. Comment pass (fresh subagent)

Skip this pass when the scope adds no comment lines (read the `+` lines of the diff), and say so in the report.

Otherwise dispatch a fresh-context subagent (comments are judged best by someone who didn't write them), read-only, with this brief and the scope:

```
Review comments in this diff only: <diff command or file list>. Do not edit files; report only.

Keep a comment only if it is one of:
- a legal or license header
- a doc comment defining a public API contract
- non-obvious behavior forced by an external dependency, platform, vendor, or protocol we cannot change
- an issue or RFC link explaining a constraint code cannot express
- a formatter or linter directive whose rule is style-only or wrong here

Everything else is flagged for deletion: narration, banners, commented-out code, workaround explanations, "IMPORTANT"/"do not remove"/"fine for now" justifications. When unsure whether a keep rule applies, flag it.
A comment explaining a surprise in OUR code is flagged "RESHAPE <symbol>": the code should be renamed, extracted, typed, or restructured so the behavior is obvious without prose.
A comment claiming a constraint ("do not remove", "must stay in this order") is flagged "ENCODE <symbol>": propose the cheapest type, test, assertion, or lint that would enforce it.

Report: file:line, verdict (DELETE / RESHAPE / ENCODE / KEEP + which keep rule), one line each.
```

Then:

- Apply DELETE flags.
- RESHAPE: do the smallest in-scope rename, extract, or type change that makes the comment unnecessary, then delete the comment. If it needs a design change beyond the task, keep the comment and add a backlog entry.
- ENCODE: add the check if it is small and in scope, then delete the comment. Otherwise keep the comment until a check enforces it, and record the constraint in `docs/backlog.md`.
- Reject flags that would delete a comment matching a keep rule.

If the tool cannot spawn subagents, do this pass yourself with the same rules, after re-reading the diff cold.

## 3. Re-verify

Deslop must not change behavior. Rerun the gates (and the proof of the current step, if inside `implement`). If anything fails, the removed code was load-bearing: restore it and record why. When the gates pass and the tree is then committed unchanged, save the gate result per DOCS.md "Gate reuse" and the report below to `<repo>/.verify/<slug>/deslop-<short SHA>.txt`, so `verify` cites both instead of redoing them.

## 4. Report (Chinese)

```
**deslop**：删除注释 <n> 条（diff 没有新增注释时写“已跳过注释审查”）/ 死代码 <n> 处 / 无依据防御 <n> 处 / 无关改动回退 <n> 处
**RESHAPE**：<symbol → 做了什么>
**ENCODE**：<约束 → 加了什么检查 / 记入 backlog>
**门禁**：<重跑结果>
```
