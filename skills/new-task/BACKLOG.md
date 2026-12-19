# Backlog: sort it out and turn it into work

For a request to tidy `docs/backlog.md` or to pick work from it. Nothing is edited before the user answers.

1. **Read** `docs/backlog.md` in `<repo>`, and in the sibling repos `AGENTS.md` names.
2. **Check every entry against the present**: the code, `git log`, the active cards, `docs/design/`. An entry is one of:
   - **已完成**: the code already does it. Cite the commit or `file:line`.
   - **过时**: the code or design it refers to is gone, or `docs/design/` now says otherwise.
   - **重复**: the same thing as another entry. Name which one survives.
   - **不值得做**: still true, but its payoff no longer covers its cost, or the condition it waits on has not appeared in the 90 days or more since its date. Give the reason.
   - **需先定设计**: it needs a decision only the user can make. It goes through `../clarify/SKILL.md` one day.
   - **可做**: clear enough to become a task.
3. **Group the 可做 entries into candidate cards**: entries that touch the same module and can share one acceptance run belong together. For each candidate give a slug, its entries, and the paths it would write. Candidates with disjoint paths can run at the same time, within Isolation's `并行上限`; say which.
4. **Post the proposal** (Chinese): one table for removals and merges with their evidence, one for candidate cards, and the list that waits on design. Then ask, in the DOCS.md "Asking the user" format, how far to go: tidy the backlog and write the cards, tidy only, or cards only. The user vetoes single rows by id.
5. **After the answer**:
   - All backlog edits, including removing the entries that became part of a card, are one small task: worktree `task/backlog-triage`, verified by `check-docs.py`, landed like any task. Other worktrees may append to `docs/backlog.md` but never remove from it, so a removal happens in one place and two branches cannot disagree about it.
   - Each card is written per step 4 of `../clarify/SKILL.md`, in its own `<repo>/.worktrees/<slug>`, and shown to the user for confirmation, and names the backlog entries it absorbed in `依据`. A candidate whose acceptance cannot be written without a decision moves to 需先定设计.
6. **Hand off**: one `/implement <absolute card path>` per confirmed card, each in its own code block, with which of them can run at the same time.
