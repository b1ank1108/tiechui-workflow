---
name: ambition
description: Read the current repository - its code, history, fixes, churn, and how it is verified - and write a few deliberately ambitious, order-of-magnitude prompts for it (100x faster, delete half the code, every fixed bug as a property test, prove the invariants), each grounded in evidence from this repo and paired with verification that cannot be gamed. Read-only; the user picks one to run. Use for /ambition.
disable-model-invocation: true
---

# ambition: prompts worth being a little delusional about

Modest asks get modest work: ask for 10% and the agent patches; ask for 100x and it has to question the design. This command finds where this repository has room for an order-of-magnitude result and writes the prompt for it. The ambition sets the ceiling; the verification attached to each prompt decides whether the result is real. It changes nothing.

Report in Chinese. Questions follow [../new-task/DOCS.md](../new-task/DOCS.md) "Asking the user".

## 1. Read the repository

- `python3 ../new-task/scripts/history.py --root <repo> --days N` (default 90; `all` in the user's message sets `--all`). It prints fix and revert commits with their files, the most-changed files, merged PRs, and workaround, compatibility, suppression, and type-escape markers, both added in the window and in the tree now.
- `docs/design/how-to-verify.md`: the gates, the feature map, and the Measurement table with its baselines. A dimension with no way to measure it gets a prompt that builds the measurement first.
- `docs/backlog.md`, open task cards, and the code itself. Measure what is cheap to measure: line counts per module (`git ls-files | xargs wc -l`), dependency counts from the manifests, a gate's run time when the user is waiting on it. Read the hot files the history points at.
- A prompt the user gave with the command narrows the scope to that area.

## 2. Pick the dimensions

Consider each, and keep the 3 to 5 where this repo shows the most room. Each kept one needs evidence from step 1: a number, a file, a commit.

| Dimension | Shape of the ask | Room shows as |
|---|---|---|
| Speed | 100x faster for `<the path a user waits on>` | A slow command, page, or gate; work on the critical path; no benchmark yet |
| Size | Delete half of `<module>` without breaking anything | Big modules, wrappers with one caller, duplicate implementations, compatibility paths, unused dependencies |
| Bugs | Every bug fixed here becomes a property test | Many fix commits, the same files fixed again, reverts |
| Invariants | Find every invariant `<state machine / protocol / data model>` relies on; prove it or find a counterexample | Locks, ordering, idempotency, money or counts, state transitions; fixes that came back |
| Feel | `<the main flow>` responds instantly and feels alive | A UI with loading states, layout shift, slow first interaction |
| Guardrails | Every rule an agent keeps breaking becomes a check it cannot bypass | Suppression markers, type escapes, workaround comments, repeated review findings |
| Architecture | Designed from scratch today, what would it be, and how do we get there without a rewrite | The same modules in most of the churn, cross-module fixes, slow builds |

Skip a dimension with no evidence. A small, tidy repository can honestly yield two prompts.

## 3. Write each prompt

Each prompt stands alone: the user pastes it into a new session or hands it to `/new-task`. Write it in Chinese, with this repo's paths, commands, and numbers filled in, in this shape:

```
<one-sentence ambitious ask, with the target>

现状：<the evidence: numbers, files, commits>

动手之前：
1. <the baseline to record first, as a command from how-to-verify.md or a benchmark to write and commit alone>
2. <the measurement that ranks where the cost is>

方向：<order-of-magnitude moves worth trying here, not 5% tweaks>

规则：
- 测试只读：不许修改、跳过或删除现有测试或放宽断言来让结果通过。
- <the dimension's own proof: before/after table, fails-before-passes-after, minimal counterexample, a check that fails on a deliberate violation>
- <what must not change: user-visible behavior, public API, data>
- 目标是冲刺线：到不了不停，守住不变项和证明，做到能做到的最好；收尾报告实测数字、卡在哪、拿掉它要付出什么。
```

The ask is ambitious; the rest is strict. A prompt without a baseline and an unfakeable proof is not done.

## 4. Report

```
## 依据
<window; commits / fixes / reverts; the 3 to 5 facts that drove the choice>

## A1 <维度>：<一句话>
为什么是这里：<evidence>
预计难度：<一行>
<the prompt in a fenced block>

## A2 ...

## 没选的维度
- <dimension>：<why not, one line>
```

End with one question in the DOCS.md format: which prompt to run now through `/new-task` (each as an option, the strongest as `a`), or none. An answer starts it as an ordinary request, so the restatement or the clarify interview still comes before any change; its target becomes a `（冲刺）` acceptance item (DOCS.md "Task card template").
