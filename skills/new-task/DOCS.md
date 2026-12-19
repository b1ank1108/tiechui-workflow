# Document conventions (shared by all tiechui-workflow skills)

## Language

- **Chinese**: every project document (`docs/**`, task cards, `backlog.md`, `how-to-verify.md`, decision records, glossary) and every reply or report to the user.
- **English**: skills, worker briefs, agent rules.
- Code, commands, identifiers, and paths stay as they are.

## Layout

```
docs/
├── design/                     Current design. Every file here must be valid right now.
│   ├── glossary.md             Domain terms
│   ├── how-to-verify.md        Commands, test tiers, shared resources, feature index (template: HOW-TO-VERIFY.md)
│   ├── verify/<feature>.md     How to drive one feature, once the feature map outgrows how-to-verify.md
│   ├── <topic>.md              How one part of the system is designed, in present tense
│   └── decisions/NNNN-slug.md  Decision records: why A over B (only ones still in force)
├── tasks/                      Active task cards, one per task
│   └── YYYY-MM-DD-slug.md
├── archive/                    Superseded design, overturned decisions, finished task cards
│   ├── design/
│   ├── decisions/
│   └── tasks/
└── backlog.md                  Issues found along the way but not handled; one line each: YYYY-MM-DD, the issue, its payoff
<repo>/.verify/<slug>/          Verification evidence: screenshots, logs, command output, gate results (gitignored)
<repo>/.worktrees/<slug>/       Per-task git worktrees (gitignored)
```

- Create directories and files lazily, only when there is something to write.
- If the project already has an ADR or design-doc location, keep using it, under the same rule: the current area holds only current content; anything stale moves out.

## Paths

- `<repo>`: the main checkout, which is the first entry of `git worktree list`, including when the session starts inside a worktree. Outside git it is the project root.
- `<trunk>`: the base branch named in the project's `AGENTS.md` when it names one. Otherwise the default branch: the branch `origin/HEAD` points to when a remote has one, else `main` or `master`, whichever exists, else the branch checked out in `<repo>`. When `<repo>` has a different branch checked out, name the base branch in the restatement.
- `<slug>`: a short kebab-case task name shared by the card (`docs/tasks/YYYY-MM-DD-<slug>.md`), the worktree, the branch `task/<slug>`, and the evidence directory.
- **Evidence always goes to `<repo>/.verify/<slug>/`, never to a `.verify/` inside a worktree.** `git worktree remove` deletes ignored files without warning. Give workers the absolute path.

## Prototype mode

If the project's `AGENTS.md` has no `tiechui-workflow` rules block (`/setup-workflow` was never run), treat it as a prototype:

- Do not create `docs/` or write design docs.
- A big task's card is written from the template to `<repo>/.verify/<slug>/card.md`, and design conclusions go into that card instead of `docs/design/`. It is never committed or archived.
- Restating, waiting for the user's ok before writing code, worktree isolation (when inside git), evidence, and scope checks still apply.
- For a big task, mention once that `/setup-workflow` would give it a docs layer. Carry on either way.

## Worktree isolation

Read-only lookups and `/clarify` interviews start in `<repo>`. As soon as a task writes task or design docs (`/clarify`, `/change-design`) or edits code (`new-task` small task after confirmation, `fix`, `implement`), it works in its own worktree so `<repo>`'s `docs/design/` always matches `<trunk>` and concurrent windows never collide:

- **No git yet**: if not inside a git repo, or `HEAD` has no commits, work in `<repo>` until an initial commit exists.
- **Ignore rules**: when `.gitignore` does not ignore `.worktrees/` and `.verify/`, add both to the exclude file. `git rev-parse --git-path info/exclude` prints its path; all worktrees share it.
- **Create or reuse** `<repo>/.worktrees/<slug>` on branch `task/<slug>` branched from `<trunk>`, after the disk check in "Shared resources". Never edit, stage, or `checkout` files in `<repo>` while running a task. A skill entered from inside a running task (`fix` or `change-design` during `implement`) stays in that task's worktree.
- **Uncommitted changes in `<repo>`**: the worktree starts from the last commit and does not contain them. Say so in the restatement when they touch what the task needs.
- **Sibling repos**: a task that changes more than one repo uses the same `<slug>` worktree and branch in each, and its card lists them on a `Repos:` header line. The card and the evidence live in the repo the task started in. Reconcile, the full gates, Landing (one approval covers every repo, merged in the listed order), and Abandoning run in every repo on `Repos:`.
- **Finding work**: `tasks.py` ("Mechanical checks") lists every task worktree and unmerged `task/*` branch with its record: an active or blocked card, a done card waiting to merge, a small task's `<repo>/.verify/<slug>/restatement.md`, a preview, or nothing. Never look for cards by hand. If a card was manually placed in `<repo>/docs/tasks/`, move it into `<repo>/.worktrees/<slug>/docs/tasks/` when `implement` starts.
- **Work from the task's checkout.** Once a task is found, read its card, the files under `依据`, and `docs/design/` (including `how-to-verify.md`) inside its worktree, never in `<repo>`: a design settled during the task exists only there.
- **A small task or fix** writes its confirmed restatement to `<repo>/.verify/<slug>/restatement.md` before creating the worktree. It is the acceptance basis for `verify` and what a later session resumes from.
- **Bootstrap**: run the `Worktree bootstrap` command registered in `how-to-verify.md`, which also brings in the ignored files the app needs to start. If none is registered, use the project's lockfile install and register it. Symlinking `<repo>`'s dependency directory is a fallback for when installing is impractical, and never when the project has workspace packages or an editable install: those resolve back into `<repo>`, so the gates would test trunk code. A symlink is not matched by a `dir/` ignore pattern, so add its bare name to the exclude file.
- **Landing**, after `/verify` passes:
  1. Inside the worktree, merge `<trunk>` into `task/<slug>`. If trunk had moved, resolve conflicts (for `how-to-verify.md` baselines keep trunk's value and re-measure), rerun the gates, and redo any real check whose files the merge touched.
  2. Record the SHAs of `<trunk>` and `task/<slug>` that the gates passed on, and ask the user whether to merge now.
  3. Once approved, take the lock `landing` ("Shared resources") and compare both SHAs with the recorded ones. If either moved, go back to step 1 before merging. Then run `git merge --no-ff task/<slug>` in `<repo>` and release the lock. If `<repo>` is not on `<trunk>`, or uncommitted changes there block the merge, stop and tell the user.
  4. Run `git worktree remove <repo>/.worktrees/<slug>` and delete the merged branch. Never remove a worktree that still has uncommitted work without asking.
- **Abandoning**, when the user drops a task: confirm once, because unmerged work gets deleted. Copy the card to `<repo>/.verify/<slug>/card.md` with `Status: abandoned` and a one-line reason in `变更记录`, then run `git worktree remove --force` and `git branch -D task/<slug>`.

## Shared resources

A worktree isolates files. Disk, ports, databases, and single-instance apps stay shared between worktrees, and the project's `how-to-verify.md` "Isolation" table records how each one is handled.

- **Disk, before creating a worktree**: compare free space (`df -h`) with the per-worktree cost registered in Isolation. The floor is the one Isolation registers, or 10 GB when it registers none (prototype mode, a draft `how-to-verify.md`). Below the floor, list the worktrees from `tasks.py` with their sizes and states, and ask the user which to remove. A `待合并` worktree holds verified work that is not on trunk yet.
- **Anything that listens or stores**: start it with its own port and data location the way Isolation says, preferring a port the OS assigns.
- **A resource that cannot be isolated** (a fixed port, a database several services or people share, a single-instance app) serves one task at a time, under a lock. Every command that uses it takes the lock first: the gates and fast proofs as much as launching and driving the app.
  - Take it with `mkdir -p <repo>/.verify/.locks && mkdir <repo>/.verify/.locks/<name>`. The second `mkdir` succeeds for exactly one caller; never pass `-p` to it.
  - Write `<slug> <PID of the process that holds the resource> <ISO time>` into `<name>/owner`. Remove the directory as soon as the run ends, pass or fail, and when the task pauses.
  - When the lock is taken, do other work and retry. A lock is stale when its owner's worktree is gone, or its PID is not running and the resource is idle (the port is free, the app is closed, the database has no session from that worktree): take it over and say so. A lock still held after 15 minutes gets one question to the user: wait, or take it over.
- **A store other people use** (a team database, a shared queue, a staging service) is read freely. A write waits for the user's ok and the lock; a schema change is delivered as SQL for the user to apply.
- **Processes**: stop only the ones you started, by recorded PID.
- **A resource Isolation does not list yet**: work out how to isolate it, use it that way, and add the row.

## Three invariants

1. **Nothing in `docs/design/` is stale.** When a design or decision is overturned, rewrite it or move it to `docs/archive/` in the same step. Never defer it.
2. **`docs/archive/` is not a source of truth.** Read it for history only. Never cite it or implement from it.
3. **The conversation is not storage.** Write design conclusions reached in conversation into the docs immediately. Otherwise, after compaction, the old docs win.

## Precedence on conflict

The user's message this turn > the current task card > `docs/design/`. `docs/archive/` never participates.

## Always-pause list

Stop and ask the user before: push, force-push, merge to trunk, deploy, data deletion, writes to a store other people use, external messages, and edits to the card's 目标/验收标准/不做. Once a card or restatement is confirmed, nothing else gets asked, and a turn never ends on a report whose next step is already decided: start that step in the same turn. End a turn only to wait for a running worker or for a user decision.

## Asking the user

Every question is plain text in the reply. Never call a question tool (`AskUserQuestion`, `request_user_input`, or the like): the user answers by typing letters.

- **Ask** only what the user alone can answer (preference, scope, facts outside the repo) or what would change 目标/验收标准/不做. **Look up** facts yourself. **Decide** reversible technical choices yourself. List under `默认决定`, each with an id the user can veto, the ones the user might overrule; routine ones go straight into the card.
- At most 5 questions a round, most consequential first. Take as many rounds as the decisions need; a question that depends on an open answer waits for the next round.
- A question is a bold line with its number and a short title, one line on what the answer decides, then 2 to 4 lettered options, one line each, naming what the option gives and what it costs. `a` is your recommendation. A yes/no question is still `a` / `b`.
- Open the round with how to reply.

```
第 1 轮，共 2 题。回复示例：1a 2c；没回的题按 a，只回 ok 表示全选 a。

**1. 数据存在哪**
决定要不要后端，也决定换设备后还能不能看到同一份账。
- a. 后端 + SQLite（推荐）：换设备可用，单机部署
- b. 浏览器本地：不用部署，数据不跟设备走
- c. 后端 + Postgres：可多机共享，多维护一个服务

**2. 要不要登录**
- a. 不做，只有你自己用（推荐）
- b. 做单用户密码

默认决定（不同意报编号）：
- D1 用 Next.js，和现有项目一致
- D2 金额按分存整数
```

**Reading the reply.** The user answers in shorthand such as `1b；2a 但是要单独建 worktree；3 再讨论`:

- Text after a letter amends that option. Open your next message with the decision as amended, so a misreading surfaces at once.
- `再讨论` or a counter-question keeps that question open. Answer what was asked, then ask it again next round with what you learned.
- A bare letter answers question 1. A question the reply leaves out takes `a`; say so in the opening line. The exception is a question on the always-pause list: it stays open until answered.
- A `默认决定` the reply does not mention is accepted.

A plain confirmation (a restatement, a finished card) needs no options: end with what to reply, such as `回 ok 开工`.

## Writing rules

- Write `docs/design/` in **present tense** describing what is ("订单状态由事件驱动更新"). No change narratives ("原来用轮询，现在改成事件"). History belongs in decision records or the task card's change log.
- Leave out paths and line numbers that go stale fast. Use symbol names when a reference is needed.
- If a behavior-preserving refactor would invalidate a sentence, that sentence is an implementation detail, not design. Delete it.
- All prose for humans (docs, task cards, reports, commit messages, PR descriptions) follows [../unslop/SKILL.md](../unslop/SKILL.md).

## Task card template

Write task cards in Chinese with exactly these headings:

```md
# <任务标题>

Status: active
Created: YYYY-MM-DD
Branch: task/<slug>
执行者：<子 agent / 主 agent 自己 / 用户点名的 agent；没定写“开工时问”>

## 目标
<一两句，用户视角：要解决什么问题>

## 验收标准
- [ ] A1 <可观察的结果> — 证明：<命令或操作路径> → <预期输出或终态>

## 不做
- <明确排除的范围；没有写“无”>

## 依据
- <引用的 docs/design 文件；不得引用 docs/archive>

## 测试切入点
- <在哪一层测：能抓什么、漏什么>

## 共享资源
- <要占用的 how-to-verify.md Isolation 资源，以及占用它的步骤；没有写“无”>

## 计划
- [ ] S1 <做什么> | 依赖：无 | 可写：<模块或路径> | 证明：<单个测试或类型检查的命令> → <预期>
- [ ] S2 <做什么> | 依赖：S1 | 可写：... | 证明：集成后：<要起应用或占共享资源的检查> → <预期>
- [ ] S3 <删除 S1 留下的旧接口> | 依赖：S2 | 可写：... | 证明：<搜索旧接口名> → 无结果

## 变更记录
<!-- YYYY-MM-DD <改了什么> — <为什么> -->

## 恢复笔记
<!-- 暂停时填写：意图 / 已验证 / 当前状态 / 下一步 / 坑 -->
```

Heading meanings: 目标 = goal, 验收标准 = acceptance criteria (each with its proof), 不做 = out of scope, 依据 = sources, 测试切入点 = test seams, 共享资源 = shared resources the steps occupy, 计划 = plan (a task graph), 变更记录 = change log, 恢复笔记 = resume notes.

- `Status` is one of `active`, `blocked`, `done`, `abandoned`. Move `done` cards to `docs/archive/tasks/`. For `abandoned`, see "Worktree isolation".
- **A step's proof is fast**: one test file or filter, or a type check, from the fast tier of `how-to-verify.md` Gates. A proof that needs the running app, a browser, or a shared resource starts with `集成后：` and is run once by the orchestrator after the step is merged.
- **A checked box means the evidence exists.** When checking, append `→ <commit SHA or path under .verify/>` to the same line. Progress is derived from the checkboxes. Never narrate progress anywhere else.
- **Only the orchestrating agent edits the card.** Workers report and never touch it, so parallel branches cannot conflict on it. A commit cannot contain its own SHA, so card edits get their own commit (`docs(card): check S2`).
- **`（冲刺）` items.** An acceptance item may carry `（冲刺）` after its number; an `/ambition` target always does. Its number is a ceiling, not a gate: the item is checked when its floor holds (every 不做 and unchanged behavior intact, every other proof passing), with the measured result against baseline appended, even when it did not move. Falling short is reported at landing, never a card edit or a question of its own.
- One card describes one thing. When scope changes, edit the card and append a line to `变更记录`.

## Mechanical checks

Scripts next to this file do what a regex or a template can do. Run them directly without reading their source.

```
python3 <this directory>/scripts/check-docs.py --root <checkout>                 # all of docs/
python3 <this directory>/scripts/check-docs.py --root <checkout> --card <card>   # one card
python3 <this directory>/scripts/check-docs.py --root <checkout> --rules         # is the AGENTS.md rules block current
python3 <this directory>/scripts/brief.py --card <card> --step S2 --align "<...>" --worktree <dir>   # the brief for one unit
python3 <this directory>/scripts/tasks.py --root <repo> --trunk <trunk>        # every task worktree and unmerged task/* branch
python3 <this directory>/scripts/baseline.py --trunk <trunk> --out <dir> <files>  # changed files as they were at the merge base
```

`check-docs.py` checks card structure (headings, a proof on every 验收标准 item, 依赖/可写/证明 and a valid dependency graph on every 计划 step, evidence on every checked box), links from the current area into `docs/archive/`, broken links, archive banners, card status versus location, and duplicate decision numbers. Fix every finding it prints. Do not eyeball what it already covers. If `python3` is unavailable, check the same things by hand and say so.

## Gate reuse

Gates are mechanical, so one run per commit is enough. When the full gates pass on a tree and that tree is committed unchanged, save the commands, exit codes, and summaries to `<repo>/.verify/<slug>/gates-<short SHA>.txt`. A later step that needs gates on the same `HEAD` with a clean tree cites that file instead of rerunning. A new commit or a dirty tree means running them again.

## Decision record format

Path: `docs/design/decisions/NNNN-slug.md`. Number = highest existing number + 1, counting archived records too.

```md
# <决定标题>

<1~3 句：背景、决定了什么、为什么。>
```

Write one only when all three hold: **hard to reverse**, **surprising without context**, **a real trade-off between alternatives**. Add `## 放弃的方案` or `## 后果` only when they add value.

## Glossary format

```md
# 术语

**订单 (Order)**：客户一次下单产生的记录，包含多个订单项。
_不要说_：单子、购买

## 关系
- 一个 **订单** 包含一个或多个 **订单项**
```

Only terms specific to this project, not general programming concepts. One or two sentences on what the term **is**, not how it is implemented.

## Archiving

Destination paths:
- `docs/design/<topic>.md` → `docs/archive/design/<topic>.md`
- `docs/design/decisions/NNNN-slug.md` → `docs/archive/decisions/NNNN-slug.md`
- `docs/tasks/YYYY-MM-DD-slug.md` → `docs/archive/tasks/YYYY-MM-DD-slug.md`

For archived `design` and `decisions` files, insert at the top (replace the second sentence with `该功能已下线。` when dropped without a replacement):

```md
> **已作废**（YYYY-MM-DD）：<一句原因>。现行内容见 [<新文件>](<相对链接>)。
```

Immediately sweep `docs/design/`, active `docs/tasks/`, and `AGENTS.md` to update or remove every link pointing to the archived file. After that, the archived file is frozen. Archived task cards skip the banner; a correct `Status` is enough.
