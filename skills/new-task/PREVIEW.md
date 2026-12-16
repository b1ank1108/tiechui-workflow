# Preview: build something to look at

Only when the user asks for one (给我预览, 出几版我挑, 先看看效果). The output is a decision, the user's eyes are the check, and speed is the whole point.

**Skipped here**: restatement and waiting for an ok, task card, tests, gates, deslop, review, verify, docs.

1. **Start building at once.** Work in `<repo>/.worktrees/preview-<slug>` on branch `task/preview-<slug>` per [DOCS.md](./DOCS.md) "Worktree isolation". When the user says which branch to preview, or asks during a running task, branch `task/preview-<slug>` from that branch instead, so the task's own worktree is never touched.
2. **Mock what is not there.** Hardcoded data and stubbed backends are fine. Reuse the project's existing preview page or mock host when it has one.
3. **Several variants** are labeled `a`, `b`, `c` and switchable in one place (a toggle, a route, a tab). Add one the user did not ask for when you see a better direction.
4. **Serve it where the user can reach it**: bind to the LAN address on an explicit free port, per the project's `how-to-verify.md` Launch. Open it once yourself to confirm it renders.
5. **Reply (Chinese)**, short: the full URL (or the command for a CLI), what each letter is with one line of trade-off, your pick, and that the server is still running. The user answers with a letter.
6. **Afterwards.** The server and the worktree stay until the user says they are done looking. Then stop the server by its PID and remove the `preview-<slug>` worktree and branch, and nothing else.

Preview code reaches trunk only through a real task: restate the chosen direction per [SKILL.md](./SKILL.md) step 3, or go to `../clarify/SKILL.md` when it is big. That task starts from `<trunk>` and treats the chosen variant as a reference to rebuild properly, not as code to merge: its mocks and variant switch stay behind.
