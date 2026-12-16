---
name: setup-workflow
description: Onboard the current project to tiechui-workflow - write the standing rules block and the project's own always-on facts into AGENTS.md, configure .gitignore, and generate docs/design/how-to-verify.md from repo files, including test tiers and how disk, ports, and databases are shared between worktrees. Safe to rerun. Use for /setup-workflow.
disable-model-invocation: true
---

# setup-workflow: onboard a project

Document conventions: [../new-task/DOCS.md](../new-task/DOCS.md). Existing docs are not migrated; only new tasks use the new layout.

Report to the user in Chinese. Generated docs are Chinese. Questions follow DOCS.md "Asking the user".

## 1. Sort what goes where

Every line setup writes has one home:

| Home | Loaded | Holds |
|---|---|---|
| The rules block in `AGENTS.md` | Every session of every agent, with or without a skill | The pack's standing rules, identical in every project: the full content of [RULES.md](./RULES.md) |
| `## 项目约定` in `AGENTS.md`, outside the block | Every session of every agent | Facts about this project that a session needs before it reads anything else and cannot find by one lookup: the base branch when it is not the default, sibling repos a task must change together, constraints the user states for this project. One line each, a pointer where a doc exists |
| `docs/design/how-to-verify.md` | When a task builds, tests, or runs something | Commands, test tiers with durations, worktree bootstrap, shared resources, feature index |
| `docs/design/<topic>.md` | When a task touches that topic | Design |
| Skills | When their command runs | Procedures. Nothing project-specific |

A line belongs in `AGENTS.md` only when dropping it would change what an agent does in a session that loads no skill. Commands, procedures, and anything a lint or test can enforce go elsewhere.

## 2. Write AGENTS.md

- **Rules block**: replace an existing marker block wholesale with the latest; otherwise append to the end; create the file if absent. Before replacing, check each line of the old block against every past version of RULES.md (`git -C <realpath of this skill directory> log -p --format= -- RULES.md`). A line found in none of them is the user's own edit: list those lines and ask whether to keep them under `## 项目约定`. Lines that only differ because the pack changed are dropped.
- **`## 项目约定`**: create or update it above the block with the facts step 1 sorts there, read from the repo (step 4 reads the same files). Keep the user's existing lines. Propose moving existing `AGENTS.md` content that fails the test in step 1 (commands, long procedures) to `how-to-verify.md` or `docs/design/`, and move it once the user agrees.
- `CLAUDE.md`:
  - Absent: create it containing only `@AGENTS.md`.
  - Present and already references `@AGENTS.md`: skip.
  - Present and already contains a marker block from an earlier run: replace that block with the latest too.
  - Present with neither: ask the user whether to add the `@AGENTS.md` line or write the block directly into `CLAUDE.md`.
- `GEMINI.md`, if present without a reference to `AGENTS.md`: same as `CLAUDE.md`.

Finish with `check-docs.py --root <repo> --rules` (DOCS.md "Mechanical checks"); it must pass.

## 3. Git config

- `.gitignore` contains `.verify/` and `.worktrees/`.

## 4. Generate how-to-verify.md (static draft)

Create or update `docs/design/how-to-verify.md` from [../new-task/HOW-TO-VERIFY.md](../new-task/HOW-TO-VERIFY.md) by reading repo files only:

1. **Interview the repo statically**: read manifests, lockfiles, `Makefile`, `justfile`, CI config, compose files, env examples, `README`, and existing tests. Prefer existing harnesses (Playwright or Cypress specs, PTY helpers, curl scripts, debug ports) over a generic recipe.
2. **Do not execute during setup**: do not run gates, download tools, launch the app, or write mock servers unless the user explicitly asks to prove verification right now. Reading sizes with `du` and `df` is fine.
3. **Gates in three tiers.** For each language in the repo, register how to run one test file or filter and how to type-check or compile only what changed, then the one-command full run, then what needs the running app. Durations start as `待实测`. In Launch, also register how to serve the app on the LAN address with an explicit port, for previews.
4. **Isolation table.** Read the sections of [../new-task/STACKS.md](../new-task/STACKS.md) for every stack the repo uses; each trap that applies here becomes a row or a registered command. Every row comes from what the repo shows:

   | Look for | Record |
   |---|---|
   | Build output and dependency directories each worktree gets (`target/`, `node_modules/`, `.venv/`, `dist/`) | Their size in `<repo>` now, so the cost of one more worktree is known; the cleanup command; a free-space floor |
   | A compiled language with a large or slow build (Rust, C++, JVM) | Whether build output can be shared between worktrees or must stay per worktree, with the reason; the per-package check and test commands |
   | Ports in dev-server config, compose files, env files, test setup | Each port and the flag or variable that changes it; whether it can bind an OS-assigned port |
   | Database and cache connection strings | Local or shared with other people; how a worktree gets its own database or data directory; when it cannot, a lock name |
   | Single-instance constraints (desktop app profile, fixed socket, container or compose project name) | How to give each worktree its own, or a lock name |
   | Ignored files the app needs to start (`.env`, local config, certificates) | How a new worktree gets them, added to `Worktree bootstrap` |

   Close with `并行上限`: how many worktrees may build or drive at once on this machine, from the sizes and constraints above.
5. **Seed the feature map and metrics**: map the 1-3 primary user-facing features from routes, commands, menus, or docs. Pick metric commands from tools already installed in the repo first, or record ad-hoc commands (`lizard`, `jscpd`, `knip`, `vulture`) with the baseline set to `待首次验证实测` (or `不可用：<原因>` when none exists). Ask before adding project dependencies.
6. **Seed `Worktree bootstrap`** from the lockfile (`pnpm-lock.yaml` → `pnpm install --frozen-lockfile`, `package-lock.json` → `npm ci`, `uv.lock` → `uv sync`, `Cargo.lock` → nothing to install). Note workspace packages and editable installs there, because they rule out symlinking the dependency directory.
7. **Preserve proven state on rerun**: keep proven commands, baselines, and gotchas. Add only missing sections, rows, and columns, marking unexecuted additions as `待实测`. Move a feature map of more than five entries into `docs/design/verify/<feature>.md` files, and run history into `<repo>/.verify/`, as the template describes. On a new file, put `> 状态：草稿（静态生成，待首次 /verify 实跑确认）` at the top.

What the repo cannot answer (which database is safe to write to, whether a remote service is shared) becomes one round of questions to the user.

## 5. Optional live proof (only when requested)

If the user explicitly asks to prove `how-to-verify.md` right now:

1. Run the full gates, then `launch → doctor → drive ONE mapped feature → keep evidence → clean up`. One feature is enough.
2. Do not build ad-hoc mock servers outside existing production boundaries. Record missing preconditions (credentials, OS dialogs, external services) in `坑` and `Not verifiable here`.
3. Confirm `<repo>/.verify/setup-workflow/` survived cleanup, fill in measured durations and baselines, and remove the `草稿` line if the run passed.

## 6. Commit

Task worktrees start from `<trunk>`'s last commit, so anything setup leaves uncommitted is missing from every task. Commit exactly the files this run wrote, and nothing else already staged or changed, on `<trunk>` in `<repo>` as `chore: set up tiechui-workflow`; in a repository with no commits this is the initial commit. When `<repo>` is not on `<trunk>`, or the user's own uncommitted changes touch those files, ask instead: commit them on `<trunk>` now, or leave them for the user.

## 7. Report (Chinese)

- What was written to `AGENTS.md`: the rules block (new, updated, or unchanged) and each line of `## 项目约定`, plus anything proposed to move out.
- Which `.gitignore` entries were written, and the commit.
- Summary of `how-to-verify.md`: detected interfaces, the three gate tiers, worktree bootstrap, the Isolation table with its parallel limit, mapped features, candidate metric tools.
- Note once that `how-to-verify.md` starts as a static draft and `/verify` backfills it during normal tasks.
- How to use it from here: every request goes through `/new-task`; confirming a task card also asks who executes, and work starts in the same session; `/implement <card>` resumes a card in a new one.
