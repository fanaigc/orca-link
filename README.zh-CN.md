# Orca Link

[English](README.md) · [查看 Skill](SKILL.md) · [参与贡献](CONTRIBUTING.md) · [MIT 许可证](LICENSE)

**Orca Link 装在你对话的编程 Agent 上，不是 Orca 插件。** 例如，你在 [Orca](https://orca.dev/) 里用 Codex 指挥 Pi，只需要给 Codex 安装。换个对话，也能找回原来的 Pi 继续工作。

## 快速开始

**1. 准备好工具。** 安装 Orca、Git 和 Node.js（含 `npx`）。你对话的 Agent 需要支持 Agent Skills，并能调用 Orca CLI。要让 Pi 等其他 Agent 干活，先安装并登录对应工具。

**2. 在任意终端安装一次。** 不用进入项目目录，也不用打开 Orca 设置。

```sh
npx skills add fanaigc/orca-link -g
```

如需选择客户端，选你用来发指令的 Agent（例如 Codex）。`-g` 让当前用户跨项目使用，无需改 `AGENTS.md` 或配置模型。

**3. 在 Orca 打开项目，启动 Codex 并新开对话。** 先试试只预览，不会启动 Pi：

> $orca-link 我想让 Pi 检查重复请求会不会导致重复退款。先给我看看你打算怎么交代，不要发送。

看到检查范围和验收条件后，就可以直接说：

> 让 Pi 按这个范围检查，只读，不改代码。

> 让刚才的 Pi 再查一下两个请求同时到达的情况。

如果没有自动触发，在 Codex 里给消息加上 `$orca-link` 前缀；其他客户端可从技能菜单选择 Orca Link。请保留 Orca 自带的 `orchestration` 技能。

<details>
<summary>只装到当前项目、手动安装、更新与卸载</summary>

- **仅当前项目**：在项目根目录运行 `npx skills add fanaigc/orca-link`，去掉 `-g`。
- **不用 npx**：将[源码 ZIP](https://github.com/fanaigc/orca-link/archive/refs/heads/main.zip) 解压，把含 `SKILL.md` 的目录改名为 `orca-link`，放进主控的技能目录，例如 `~/.agents/skills/orca-link/`。
- **已用软链接安装**：不用重装，直接在原仓库拉取更新。卸载时只移除链接，保留源码。
- **通过 Skills CLI 全局安装**：更新用 `npx skills update orca-link -g`，卸载用 `npx skills remove orca-link -g`。更改后重新打开主控对话。

</details>

## 42 秒看懂协作

![两个 Codex 主控并行委托收款和退款；换新对话后分别找回原 Pi，33 项测试通过](assets/demo-zh.gif)

**42 秒 · 真实任务回放** ｜ 00:00 委托并行开发 → 00:14 退回原 Pi 修复 → 00:21 新对话续接 → 00:35 验收

根据真实 Orca CLI 和 Pi 会话记录剪辑重绘，提示词和命令已精简、标识已匿名化，非桌面录屏。两个新对话只提供功能名和接管授权，没有粘贴旧会话 ID。

## 日常使用

Orca Link 是独立的社区 Skill。你决定谁来做、能改什么；它整理交接内容、找回原执行者并核查结果。[Orca 官方能力](https://orca.dev/docs/cli/orchestration)负责派单和回报。小改动可以留在原对话，不必启动其他 Agent。

| 目的 | 直接对主控说 |
| --- | --- |
| 第一次真实派单 | “让 Pi 对照刚才的方案只读检查当前 diff，指出一个能复现的问题；没发现就说还缺哪些验证。” |
| 实现 | “按照定好的方案让 Pi 实现，只改订单服务和测试，最后你验收。” |
| 续接 | “让刚才的 Pi 补上超时重试的测试，不要再开一份实现。” |
| 方案对比 | “请 AGY 和 Grok 独立比较这两个设计，不改代码。意见不一致时，用我们的约束判断。” |
| 不委派 | “这次你自己做，不要派单。” |

## 续接与并行

两个对话同时处理收款和退款时，给任务不同的名称和不重叠的文件范围。新对话可以说：

> $orca-link 找回这个项目处理退款幂等的 Pi，先告诉我匹配的是哪一项，不要接管。

确认后说：“原主控已停，允许当前对话接管退款任务，让原 Pi 补跨商户测试。” 接管会改变 Run 的协调归属，当前对话也可能解绑其他 Run。原主控仍忙、目标不唯一或回执不明时先核实，不按最新标签猜测。需要同时协调多个任务时，分别使用不同主控对话。

**找不到原任务？** 先提供功能名、模块路径或旧回执。只读助手最多检查当前工作目录下 10 条执行记录、4 个 Run；匹配的是任务标题片段，不是全文。索引关闭不影响按标题查找。分页、分叉、同名任务或其他工作目录都可能需要额外线索。找到记录并不保证原会话仍在线。

## 进阶用法

<details>
<summary>四个角色与共享设计文档</summary>

## 四角色一句话协作与共享架构文档

你只需说一句大白话，Orca Link 会按需加载对应的单步角色规范（绝不自动串联下一阶段），并默认把共享蓝图存放在 `~/.cache/orca-link/<项目>/tasks/<key>/arch.md`（不弄脏 git 状态、跨 worktree 可读；如果你口头指定项目内路径则优先用你指定的）：

- [explore](references/roles/explore.md) — “让 Pi 查下 `logs/error.log` 报错原因”：只读限目录、严禁贴日志原文，只回精简 `路径:行号` 与结论。
- [architect](references/roles/architect.md) — “这部分架构让 Codex 设计一下”：只读代码，输出含接口契约、排除项与 2-3 条可执行验收反例的蓝图到共享文档。
- [review](references/roles/review.md) — “让 AGY 评估下这个架构（或当前 diff）”：只读、直读共享文档或真实 diff、严禁带预设结论、限范围快回。
- [implement](references/roles/implement.md) — “按定好的方案让 Pi 开发”：单写者读已定案共享文档（删去被推翻的旧方案）、跑聚焦测试闭环、回来按真实 diff 与反例验收；1-2 个文件的小改动优先留在热会话原地完成。

双向借脑同样顺畅：既支持强主控指挥评审/便宜写手，也支持便宜主控（如 DeepSeek）请强模型出架构与反例、自己落地后沿原 `Dispatch` 发 diff 回审。

新设计在 architect 查询中加 `--new-task`，将返回的 `sharedArch.task` 留在 Orca 任务说明里。后续用 `--task KEY` 复用 `tasks/KEY/arch.md`。同仓库的 Git worktree 共享目录，不同任务独立；无任务键兼容旧 arch.md。普通目录按真实路径区分，旧关联工作树的文件可显式指定原路径。

</details>

<details>
<summary>选择默认模型与思考强度</summary>

## 可选本地模型配置

模板仅作示例，模型 ID 以本机为准。下方复制命令会跳过已有配置。

零配置即可直接使用（走各 Agent 自身默认模型）。若想为不同角色（`explore`、`architect`、`review`、`implement`）及每个 Agent 配置默认模型与角色覆盖，把模板 [config/models.example.json](config/models.example.json) 复制到 `~/.config/orca-link/models.json` 修改即可（也可用项目内 `.orca-link.json` 覆盖）：

```sh
mkdir -p "$HOME/.config/orca-link"
cp -n config/models.example.json "$HOME/.config/orca-link/models.json"
```

可用 `orca agent models --environment local --agent <id> --json` 查询本机各 Agent 真实的模型 ID 与支持的 `--effort` 档位。某个角色未单独配置时自动回退到 `agents.<id>.default`；口头点名永远优先，续接原 `Dispatch` 时保持已有热会话模型不冷重启。

也可以直接用自然语言让主控通过 [scripts/config.py](scripts/config.py)（`show`、`models`、`set`、`unset`、`init`）完成查看与修改——例如先问“目前我有哪些已配置的代理”、再问“Codex 有哪些模型”、最后说“把 Codex 的架构模型改成 xx”即可。`status.py` 始终保持纯只读；`config.py` 仅在你明确要求修改配置时，按本机 Orca 实时模型与档位校验通过后原子写入：

```sh
python3 scripts/config.py show
python3 scripts/config.py models --agent codex
```

</details>

<details>
<summary>如何验收结果</summary>

## 谁来验证

优先选择最简单的正确实现。迭代时跑聚焦检查；风险高或检查失败时按[反例验收](references/verify.md)区分正确和看似正确的实现。比如同一商户用请求号 42 改金额被拒后，按原金额重试仍应返回原订单。条件允许时，在隔离副本里故意让冲突覆盖原订单，确认测试真能发现问题。不要在工作区注入故障。只回报改动、命令、结果、关键反例和未验证项，不贴完整日志。

主控核对实际改动范围，独立检查风险最高的一项；有疑点再展开。这是分工策略，不保证降低 Token。比较用量时把主控的未缓存输入、缓存输入、输出与执行者用量分开。

</details>

<details>
<summary>查询额度与历史任务</summary>

## 只读查询与限制

**额度与续接**：可选的[只读助手](scripts/status.py)仅需 Python 3.9+。在 Skill 目录运行 `python3 scripts/status.py` 查询本机安装项及额度。加 `--worktree path:/绝对路径` 可查看该项目的会话。以下查询均不派单；角色查询还会检查额度：

| 选项 | 返回内容 |
|---|---|
| `--recover refund` | 只读核对同项目任务标题与追单链，不接管、不发送 |
| `--find "订单幂等"` | 在已开启的 Orca 历史索引里按项目搜索对话，另列该工作区近期派发候选，不自动认人 |
| `--run run_…` | 按任务标题核对这个 Run 里的派发记录 |
| `--dispatch ctx_…` | 核对派发、上游关联、活跃证据、Orca 报告的模型和启动设置 |
| `--role <角色> [--agent <id>]` | 一次解析角色/Agent 模型配置（`defaults` + `agents`）、确定性共享架构路径 `sharedArch.path`、安装状态和额度（`explore` / `architect` / `review` / `implement`） |

范围受当前 Run、可用索引和分页限制。标题、标识可能敏感；不输出聊天正文或账号记录。部分查询失败保留有效结果并返回非零状态。已过重置时间、超过 15 分钟、无法匹配的额度视为未知。启动模型不等于路由后端，Pi 的 `group/…` 不能推断实际模型和余额。建议优先比较能力、已有上下文、增量付费和重置时间，不跨服务商相加。见[找回与推荐](references/lookup.md)。

**举例**：“让昨天改订单的 Pi 查一下哪些调用方依赖旧格式，只给位置和证据，别改代码。” → “把第二条退给原作者，先补回归再修。” 查证不转移修改权。必要时核对最新回执；有歧义时才追问，不跨聊天自动接管 Run。

</details>

## 排查问题

| 现象 | 处理方法 |
| --- | --- |
| 找不到 Skill | 检查目录名和 `SKILL.md` 的位置，避免重复安装，再重新加载。 |
| `no_active_sender_terminal` | 从项目对应的 Orca 终端或受支持的聊天启动主控，不借用其他终端的身份。 |
| `consumer_fenced` | 新对话可能未绑定原 Run。核查送达和原主控后再授权续接，切勿重复发送。 |
| `selector_not_found` | 在 Orca 中打开正确的仓库或目录，核对实际工作路径，而不是当前聚焦的标签页。 |
| `runtime_access_denied` | 沙箱阻止了命令连接 Orca。使用客户端正常的授权机制，重启 Orca 不会授予权限。 |
| 执行者看不到修改 | 新 Git 工作区不一定包含未提交改动。先核对审查对象，避免重复派单。 |
| 超时或 429 | 检查原任务状态。两者都不能证明执行者已停写或额度耗尽。 |

**能力边界**：实际派单可能把任务上下文发送给其他供应商并使用其额度。“只读”是工作指令，不是操作系统隔离。Skill 不修改权限、不轮换账号、不保证缓存命中，也不运行常驻调度器。

[Orca CLI 命令参考](https://orca.dev/docs/cli/reference) · [Orca 官方技能](https://orca.dev/docs/cli/skills)
