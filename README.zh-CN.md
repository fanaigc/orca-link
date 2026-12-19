# Orca Link

[English](README.md) · [查看 Skill](skills/orca-link/SKILL.md) · [参与贡献](CONTRIBUTING.md) · [MIT 许可证](LICENSE)

**在 [Orca](https://orca.dev/) 里让不同的编程 Agent 分工，换个对话也能找回原来的执行者。**

> 让 Codex 设计退款接口 → 让 Pi 实现 → 新开对话，让原来的 Pi 补并发测试。

## 安装一次，跨项目使用

在 Orca 终端运行（需要 Git 和 Node.js 22.20+；推荐安装 Python 3.10+，用于配额查询、模型配置与任务恢复辅助脚本）：

```sh
npx skills add fanaigc/orca-link -g
```

看到 **Additional agents**？上方 **Universal** 已包含的客户端不用再选。用空格勾选或取消额外客户端，按 Enter 确认。

提示：`npx skills` 会执行 [skills.sh](https://skills.sh/fanaigc/orca-link/orca-link) 安全审计。如因本技能读取本机历史标题元数据或调用 Orca CLI 派单而出现提示，可先查看完整审计报告再确认安装。

**在 Orca 里新开对话，直接说：**

> 让 Pi 检查退款逻辑，只读，不改代码。

没自动触发？在 Codex 里加上 `$orca-link` 前缀，或从客户端技能菜单选择 Orca Link。

## 更新

GitHub 上的新版本不会自动装到本机。运行：

```sh
npx skills update orca-link -g
```

然后新开对话。卸载和检查更新见 [skills 命令说明](https://github.com/vercel-labs/skills/blob/main/docs/commands.md)。

## 还可以这样说

**谁发起，谁主控。** 下面的 Agent 都可以互换，任意一步都能单独用，不会自动派下一单。

| 想做什么 | 直接说 |
| --- | --- |
| 问额度与建议 | 看看谁还有额度，推荐谁来做退款设计，先别派单。 |
| 查原因 | 让 Pi 查退款失败的日志，只回报位置和结论。 |
| 设计 | 请 Codex 设计退款幂等方案，先别改代码。 |
| 评审方案 | 让 AGY 深度评审这份方案，重点看并发退款，只提建议。 |
| 修订写回 | 采纳第二条，让刚才的 AGY 把它写回原方案。 |
| 实现 | 让 Pi 按定稿实现，只改退款模块，补重复请求测试。 |
| 评审代码 | 让 AGY 只读评审未提交的退款改动，重点查并发竞态。 |
| 换对话继续 | 找回昨天做退款的 Pi，先确认是哪项任务，不要接管。 |
| 配置模型 | 查看当前模型配置和 AGY 可用模型，再更新它的 deep 档位。 |

咨询、排查和评审默认只读，只回消息。交给别人实现的设计会写入同一份共享方案——优先用你指定的文档，否则保存在本机缓存并按修订哈希校验。让评审者“写回”时，才把同一执行者切为方案作者。也可以跳过设计，直接委托开发。

只需给主控安装 Orca Link，并确保它能调用 Orca CLI。接任务的 Agent 需已安装并登录。派单会向目标提供商发送任务内容，可能消耗额度。

**日常使用无需配置。** 权限边界（`readonly` / `spec` / `code`）与模型档位（`default` / `deep`）相互独立：可以先说“让 AGY 深入排查，只读”，再说“让刚才的 AGY 修复并补测试”，续接沿用原会话。需要自定义两档模型时，直接让主控查看或修改 [模型配置](skills/orca-link/references/lookup.md)（全局 `~/.config/orca-link/models.json` 或项目 `.orca-link.json`），会自动向 Orca 实时校验可用模型与 effort 档位。

## 40 秒演示：设计、评审写回、实现与跨对话续接

![Orca Link 完整协作演示：Codex 写共享退款方案、AGY 只读深审后切权限写回、Pi 按定稿实现、新对话免会话 ID 找回原 Pi 补并发测试](assets/demo-zh.gif)

基于 Orca Link 真实协议绘制的工作流演示：包含额度检查、只读评审原地切写回、按修订号交付实现，以及原主控空闲后经用户授权的免 ID 跨对话接管。

<details>
<summary>如何指定安装到 Claude Code 或其他 Agent？</summary>

用 `-a` 指定客户端，跳过选择列表。例如，安装到 Claude Code：

```sh
npx skills add fanaigc/orca-link -g -a claude-code
```

换用其他 Agent，替换末尾的 `claude-code` 即可。也可以同时指定多个，例如 `-a codex pi`。

| Agent | `-a` |
| --- | --- |
| Codex | `codex` |
| Pi | `pi` |
| AGY (Antigravity CLI) | `antigravity-cli` |
| Cursor | `cursor` |
| Gemini CLI | `gemini-cli` |
| OpenCode | `opencode` |

注意：上表 `-a` 值是 `npx skills` 安装主控时的客户端标识；Orca 派单和模型配置使用的执行者 ID（如 `codex`、`pi`、`antigravity`、`claude`、`grok`）以 `orca agent installed` 输出为准。

</details>

[模型配置与任务查找](skills/orca-link/references/lookup.md) · [skills 命令说明](https://github.com/vercel-labs/skills/blob/main/docs/commands.md)
