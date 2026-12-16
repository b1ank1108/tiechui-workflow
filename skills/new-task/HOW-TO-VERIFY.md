# how-to-verify.md template

The agent writes and maintains the project's `docs/design/how-to-verify.md` from this template. The file content is Chinese.

**Sources**: interview the repo, not the user. Read `package.json`, `Makefile`, `justfile`, CI config, `README`, compose files, and existing tests. Prefer existing harnesses first (Playwright or Cypress specs, PTY helpers, curl scripts, debug ports) before picking a generic recipe.

**Keep it an index.** Every task reads this file, so it holds commands and facts, one line each where possible. Once the feature map has more than five entries, each feature moves to `docs/design/verify/<feature>.md` and this file keeps one index line per feature; a task opens only the features it touches. Run history is evidence and goes to `<repo>/.verify/`, never into this file.

**Draft vs. proven**: a file that has never been executed live is a draft. `/setup-workflow` generates it statically and puts `> 状态：草稿（静态生成，待首次 /verify 实跑确认）` at the top without launching the app or downloading tools. Subsequent `/verify` runs execute the checks relevant to each task, confirm evidence survives cleanup, fill in durations and sizes still marked `待实测`, and remove the `草稿` line once gates and at least one real check pass. Measured values are written once and changed only when they turn out wrong: run history lives in `<repo>/.verify/`, and rows every task rewrites conflict when parallel tasks land.

**Honest boundaries**: mocks are allowed only where a production boundary already isolates the external system. Do not build ad-hoc fake servers to force a pass. When a precondition is missing (credentials, native OS dialogs, external services), record it under that feature's `坑` and `Not verifiable here`. Never weaken a check to make it pass.

**Measurement rules**:
- Rule: **only get better**. A new violation versus baseline is a failure. Pre-existing problems fail only when the change adds more.
- During static setup, leave the baseline column as `待首次验证实测`. The first `/verify` run that measures a metric writes the result into the table.
- Rewrite a baseline cell only when it was `待首次验证实测` or it turned out wrong. Every task merges this file, so needless rewrites become merge conflicts.
- A metric with no usable tool, or a tool that produces invalid output, is written as `不可用：<原因>` so later runs skip it. Never pretend it was measured.
- Running a tool ad hoc (`npx`, `pipx run`, `uvx`) during `/verify` is fine. Ask the user before adding anything to project dependencies.

```md
# 怎么验证这个项目

> 状态：草稿（静态生成，待首次 /verify 实跑确认）

## Surface
<用户接触的界面：Web / CLI / TUI / API / 库，主界面在前；多仓库或多语言时每个部分一行>

## Gates
| 层 | 检查 | 命令 | 通过标准 | 耗时 |
|---|---|---|---|---|
| 快（每步） | 类型或编译检查 | <只查改到的包或 crate 的写法> | | 待实测 |
| 快（每步） | 单个测试 | <命令 + 文件路径或过滤条件的写法> | | 待实测 |
| 全量（每波合入后、收尾各一次） | 格式、lint、类型、全部测试 | <一键命令> | 退出码 0 | 待实测 |
| 真实界面（验收时一次） | 见 Launch、Drive | | | 待实测 |

## Worktree bootstrap
<在新建的 worktree 里按 lockfile 装依赖的命令和耗时；有 workspace 包或 editable install 时写明“禁止软链依赖目录”>

## Launch
<从空数据目录到“可用”的命令；就绪信号（可用，而不只是进程活着）；端口、环境变量、种子数据>
<局域网预览：绑定局域网地址并显式指定端口的启动命令；有现成的预览页或 mock 数据入口时写在这里>

## Doctor
<一条只读健康检查：这个实例值得驱动吗>

## Drive
<怎样像用户一样操作：Playwright/浏览器、tmux/PTY、curl、直接调用库；用稳定句柄：ARIA、data 属性、提示字符串>

## Feature map
<五个以内直接写在这里；超过后每个功能一个文件，这里只留索引行：- <功能名>：verify/<feature>.md>
### <功能名>
- 用户入口：<从用户视角怎么到达>
- 驱动：<动作 + 命令>
- 可观察终态：<界面 / 输出 / 副作用（文件、数据库行、消息）>
- 坑：<...>
- 已实测：<是 / 未实测>
<!-- 不许为了让验证通过而削弱验证路径 -->

## Evidence
<存放在 <主目录>/.verify/<任务 slug>/，不放在 worktree 里（删 worktree 时会一并删掉）；格式：截图、终端记录、响应体、副作用快照>

## Cleanup
<只杀自己启动的进程，不按进程名杀；清理后证据仍在>

## Isolation
| 资源 | 现状 | 每个 worktree 怎么隔离 | 隔离不了时 |
|---|---|---|---|
| 磁盘 | <构建产物目录和依赖目录，各自实测大小；多一个 worktree 多占多少> | <各自一份，还是可以共享及原因；省空间的构建参数> | 清理命令：<...>；可用空间低于 <N> GB 时不再新建 worktree，构建前低于它就停下汇报 |
| 端口 | <应用和测试监听哪些端口，写在哪个配置里> | <换端口的参数或环境变量；能让系统分配空闲端口就用它> | 锁 `<名字>` |
| 数据库与外部状态 | <连接串写在哪；本地还是多人共享> | <每个 worktree 一个库名或数据目录的做法> | 锁 `<名字>`；只读检查可以并行 |
| 单实例限制 | <如桌面应用的用户数据目录、固定 socket、容器名> | <...> | 锁 `<名字>` |

并行上限：<同一时间最多几个 worktree 在构建或驱动，以及原因>

## Measurement
| 指标 | 工具与命令 | 基线（日期 / commit） | 阈值 |
|---|---|---|---|
| 复杂度 | <如 lizard、eslint complexity、gocyclo、clippy> | 待首次验证实测 | 新代码单函数 CRAP < 10 或圈复杂度 < 10 |
| 重复 | <如 jscpd> | 待首次验证实测 | 相似度 ≥ 0.8 的不新增 |
| 覆盖率 | <如 c8、coverage.py、cargo-llvm-cov> | 待首次验证实测 | 不低于基线 |
| 变异测试 | <如 Stryker、mutmut、cargo-mutants、PIT；可选> | 待首次验证实测 | 改动范围内无存活变异体 |
| 死代码 | <如 knip / ts-prune（TS）、vulture（Python）、clippy dead_code + cargo-udeps（Rust）、deadcode / staticcheck（Go）> | 待首次验证实测 | 不新增未使用的导出、函数、依赖 |
| 性能 | <仅相关时：指标 / 探针 / 基线 / 判定规则> | | |

规则：只许变好，相比基线出现新增违规即失败。

## Not verifiable here
<这里验证不了的（鉴权、特定操作系统、外部服务）以及替代验证方式>
```
