---
name: retro
description: Read what the user typed to Claude Code, Codex, and Antigravity over the last days, with credentials masked, find the problems that keep recurring (repeated instructions, corrections, requirements added after the card, context restated, manual fixes), and propose where each one should be fixed. Read-only. Use for /retro.
disable-model-invocation: true
---

# retro: what the user keeps having to say

Every recurring instruction or correction in the user's prompts is something the workflow, the project's docs, or the code failed to carry. This command finds those and says where each belongs. It changes nothing.

Report in Chinese. Questions follow [../new-task/DOCS.md](../new-task/DOCS.md) "Asking the user".

## 1. Collect

```
python3 <this directory>/scripts/prompts.py [--days N] [--all]
```

- Default: the last 14 days, the current project and its worktrees. A number in the user's message sets `--days`; "所有项目" or `all` sets `--all`.
- Histories copied from another machine: add `--home <dir>`.
- Run the script without reading its source. It prints counts and writes the prompts, grouped by session with credentials masked, to one private file that every run overwrites; its path is the last line of output. Read that file in full.
- **Privacy.** The history files hold passwords and keys the user pasted. Read prompts only through this script, never the history files or session transcripts themselves. Quote only what the listing shows; if something in it still looks like a credential, leave it out of the quote. Send none of it to a web tool or an external service, and copy none of it into the repository.
- A listing over 2000 lines: narrow the window, or split it by project and give each part to a read-only subagent that returns classes in the format of step 4.
- `Prompts: 0`: say so with the window and scope, suggest `all` or more days, and stop.

## 2. Find the classes

A **class** is the same kind of thing said **3 times or more across 2 or more sessions**. Look for:

| Signal | What it shows |
|---|---|
| The same instruction again (注意磁盘, 开到局域网, 用中文, 建 worktree) | A standing rule or a registered fact is missing, or is written down and not followed |
| A correction (不对, 不是这个, 我说的是, 还是不行, 怎么又) | The agent misread the request, or reported done on something that did not work |
| A requirement added or changed after `/implement` started | The card missed it: a question clarify did not ask, or a default the user would have vetoed |
| Context the user restates (a host, a port, a path, which branch, how to open the app) | A project fact that is not in `AGENTS.md` or `how-to-verify.md` |
| A question the agent should have answered unasked (做完了吗, 在哪看, 怎么打开, 为什么这么慢) | A report or a status line that leaves it out |
| The user doing the agent's work (我手动合了, 我自己改了, 我重启了) | A step the workflow stalls on or pauses for needlessly |
| An answer to a lettered question that carries a condition or a rewrite | The options missed what the user wanted |
| A session that opens with a long paste of the previous session's state | Hand-off between sessions is losing something |

Count occurrences from the listing. One prompt can belong to two classes. Things seen once or twice go to the short list at the end of the report, not into a class.

## 3. Place each class

Before proposing a fix, read what is already there: the project's `AGENTS.md`, `docs/design/how-to-verify.md`, and the skill file that owns the step.

| The class is | It lands in |
|---|---|
| A fact about this project | `## 项目约定` in `AGENTS.md` when every session needs it, else the matching section of `how-to-verify.md` |
| A step the workflow skipped, did late, or asked badly | The skill file that owns the step: name the file and section and give the sentence to add or change |
| The same defect in the product | A test, a lint, or a type; one line for `docs/backlog.md` |
| A preference that holds in every project | The user's global instructions file |
| Already written down and still repeated | The rule is not working. Say where it is written and why it is likely missed (wrong layer, buried, not loaded by that tool). Never propose a second copy. |

The listing holds only the user's side, so a cause is 推断 unless a file you read confirms it; then it is 实测 and names the file.

## 4. Report

```
## 范围
<N 天；<项目> 或 全部项目；N 条输入 / N 个会话（claude n，codex n，antigravity n）；未计入 n 条及原因>

## 问题
### P1 <一句话说清问题>（n 次 / n 个会话）
- 例：<日期 工具>“<原话>”（最多两条）
- 原因：<...>（推断 | 实测：<文件>）
- 建议：<改什么> → <落在哪个文件的哪一节>

## 只出现一两次
- <一行一条>

## 凭据
<脚本报告脱敏 n 处时才写：有 n 处密码或密钥被打进了输入，明文留在各工具的历史文件里，列出脚本 `Read from` 里脱敏数不为 0 的文件路径，不写出值>

回编号我来落地（如 P1 P3）。
```

Keep the closing line as written.

Order `问题` by what each class costs the user: a correction round costs more than a repeated phrase. At most 8 classes; fewer real ones beat a padded list.

Applying the proposals the user picks depends on where each one lands:

- **A file in this project** (`AGENTS.md`, `how-to-verify.md`, code): a new request through `../new-task/SKILL.md`.
- **A skill file of this pack**: the pack lives in its own repository (`realpath` of this skill's directory). Give the user the change and the command to run there, `/new-task <the change>`, rather than editing the installed copy from this project.
- **The user's global instructions file**: show the diff, apply it after the user's ok. No worktree, no gates.
