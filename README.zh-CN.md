# Orca Link

[English](README.md) · [查看 Skill](SKILL.md) · [参与贡献](CONTRIBUTING.md) · [MIT 许可证](LICENSE)

**在 [Orca](https://orca.dev/) 里让不同的编程 Agent 分工，换个对话也能找回原来的执行者。**

> 让 Codex 设计退款接口 → 让 Pi 实现 → 新开对话，让原来的 Pi 补并发测试。

## 安装一次，跨项目使用

在 Orca 终端运行（需要 Git 和 Node.js 22.20+）：

```sh
npx skills add fanaigc/orca-link -g
```

看到 **Additional agents**？上方 **Universal** 已包含的客户端不用再选。用空格勾选或取消额外客户端，按 Enter 确认。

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
| 查原因 | 让 Pi 查退款失败的日志，只回报位置和结论。 |
| 设计 | 请 Codex 设计退款幂等方案，先别改代码。 |
| 评审 | 让 AGY 评审这份方案，重点看并发退款，只提建议。 |
| 修订 | 采纳第二条，让刚才的 AGY 把它写回原方案。 |
| 实现 | 让 Pi 按定稿实现，只改退款模块，补重复请求测试。 |
| 换对话继续 | 找回昨天做退款的 Pi，先确认是哪项任务，不要接管。 |

咨询、排查和评审只回消息。交给别人实现的设计会写成一份共享方案，优先用你指定的文档，否则保存在本机缓存。让评审者“写回”时，它才转为方案作者。也可以跳过设计，直接委托开发。

只需给主控安装 Orca Link，并确保它能调用 Orca CLI。接任务的 Agent 需已安装并登录。派单会向目标提供商发送任务内容，可能消耗额度。

**日常使用无需配置。** 可以说“让 AGY 深入排查，只读”，再说“让刚才的 AGY 修复并补测试”。新任务可选配 [日常与深度两档模型](references/lookup.md)，续接沿用原会话。旧角色配置仍可用。

## 42 秒演示：两项任务并行，换对话继续

![两个 Codex 对话分别委托收款和退款，新对话找回原 Pi，33 项测试通过](assets/demo-zh.gif)

真实会话日志重绘，非桌面录屏。00:21 开始续接：原主控已空闲，用户明确授权接管，未提供旧会话 ID。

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

</details>

[模型配置与任务查找](references/lookup.md) · [skills 命令说明](https://github.com/vercel-labs/skills/blob/main/docs/commands.md)
