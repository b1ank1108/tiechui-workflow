<!-- tiechui-workflow:start -->
## Working rules (tiechui-workflow)

Project rules written outside this block win over it on conflict.

Language: project documents and replies to the user are in Chinese.

Docs have three layers:
- `docs/design/`: current design, present tense, valid right now. `how-to-verify.md` there holds this project's commands, test tiers, and shared resources (disk, ports, databases).
- `docs/tasks/`: active task cards: goal (目标), acceptance criteria each with its proof (验收标准), out of scope (不做), plan (计划).
- `docs/archive/`: superseded design, overturned decisions, finished cards. **History only. Never a source for implementation.**

Precedence on conflict: the user's message this turn > the current task card > `docs/design/`.

1. For any request that changes files, typed as a command or not, first read and follow `new-task/SKILL.md` in your tool's skills directory. Without it: restate goal, acceptance criteria, out of scope, expected change; recommend parallel subagents when parts touch disjoint files; with no confirmed task card, wait for the user's ok. Then work in `.worktrees/<slug>` on branch `task/<slug>` through verification.
2. A confirmed task card or restatement authorizes work through verification. Stop to ask only before: push, force-push, merge to trunk, deploy, data deletion, writes to a store other people use, external messages, and edits to the card's 目标/验收标准/不做. If running something can answer a question, run it.
3. Ask the user in plain text: numbered questions, each with lettered options, `a` being your recommendation. Never call a question tool.
4. When a design or decision changes: docs first, then code. The old content moves to `docs/archive/`; old and new never sit side by side.
5. Change an interface in place: migrate every caller and delete the old path in the same change. No alias, forwarding wrapper, dual read, or fallback flag unless the task card names who needs it.
6. While working, run the narrowest check (one test file, a type check). Run the full gates once before saying done. A test goes through a public interface and fails when the behavior breaks.
7. Before saying "done", show real-run evidence for each criterion and label each conclusion measured / inferred / guess. Green unit tests alone, "it compiles", and self-reports are not evidence.
8. Do nothing unrequested; record other issues in `docs/backlog.md`. Keep the diff free of narrating comments, commented-out code, unsupported guards, dead code, debug leftovers, and unrelated edits.
9. Launched by another agent to do one unit of a task card: read the worker contract your brief names before anything else (`new-task/WORKER.md` in your tool's skills directory).
<!-- tiechui-workflow:end -->
