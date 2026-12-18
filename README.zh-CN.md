# Orca Link

[English](README.md) · [查看 Skill](SKILL.md) · [参与贡献](CONTRIBUTING.md) · [MIT 许可证](LICENSE)

**在 [Orca](https://orca.dev/) 里让不同的编程 Agent 分工，换个对话也能找回原来的执行者。**

> 让 Codex 设计退款接口 → 让 Pi 实现 → 新开对话，让原来的 Pi 补并发测试。

## 安装一次，跨项目使用

在 Orca 终端运行（需要 Git 和 Node.js 22.20+）：

```sh
npx skills add fanaigc/orca-link -g
```

如果提示选择客户端，选你常用的 Agent。**在 Orca 里新开对话，直接说：**

> 让 Pi 检查退款逻辑，只读，不改代码。

没自动触发？在 Codex 里加上 `$orca-link` 前缀，或从客户端技能菜单选择 Orca Link。

## 还可以这样说

| 想做什么 | 直接说 |
| --- | --- |
| 查原因 | 让 Pi 查退款失败的日志，只回报位置和结论。 |
| 设计 | 请 Codex 设计退款幂等方案，先别改代码。 |
| 实现 | 让 Pi 按定稿实现，只改退款模块，补重复请求测试。 |
| 评审 | 请 AGY 检查刚才的改动，重点看并发退款。 |
| 换对话继续 | 找回昨天做退款的 Pi，先确认是哪项任务，不要接管。 |

只需给发起协作的 Agent 安装 Orca Link。它需要能调用 Orca CLI；接任务的 Agent 只需已安装并登录。派单会向目标提供商发送任务内容，可能消耗额度。

## 42 秒演示：两项任务并行，换对话继续

![两个 Codex 对话分别委托收款和退款，新对话找回原 Pi，33 项测试通过](assets/demo-zh.gif)

真实会话日志重绘，非桌面录屏。00:21 开始续接：原主控已空闲，用户明确授权接管，未提供旧会话 ID。

<details>
<summary>换了 Agent 找不到 Orca Link？</summary>

Codex、Pi 和新版 AGY 通常直接读取 `~/.agents/skills/`，不用重装。Claude Code 若未识别，可在 macOS 或 Linux 上把同一份 Skill 软链接到它的目录：

```sh
src="$HOME/.agents/skills/orca-link"
dest="$HOME/.claude/skills"
test -f "$src/SKILL.md" && mkdir -p "$dest" &&
  test ! -e "$dest/orca-link" && ln -s "$src" "$dest/orca-link"
```

如果 AGY 也没识别，把上面的 `.claude/skills` 换成 `.gemini/config/skills`。已有同名目录时不要覆盖。完成后新开对话。

</details>

[模型配置与任务查找](references/lookup.md) · [更新与卸载](https://github.com/vercel-labs/skills/blob/main/docs/commands.md)
