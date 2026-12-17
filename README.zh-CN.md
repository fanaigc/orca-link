# Orca Link

[English](README.md) · [查看 Skill](SKILL.md) · [参与贡献](CONTRIBUTING.md) · [MIT 许可证](LICENSE)

**在 [Orca](https://orca.dev/) 里让不同的编程 Agent 分工，换个对话也能找回原来的执行者。**

> 让 Codex 设计退款接口 → 让 Pi 实现 → 新开对话，让原来的 Pi 补并发测试。

## 安装

Orca Link 是给**你正在对话的 Agent** 用的 Skill，不是 Orca 插件。比如你用 Codex 指挥 Pi，只需给 Codex 装。

在 Orca 项目终端运行（需要 Git 和 Node.js 22.20+）：

```sh
npx skills add fanaigc/orca-link -g
```

如果提示选择客户端，选你用来派单的那个。去掉 `-g` 则只装到当前项目。

<details>
<summary>想让 Codex、Pi、AGY 和 Claude Code 轮流指挥？</summary>

改用下面这条命令，保留你要用的客户端即可：

```sh
npx skills add fanaigc/orca-link -g -a codex pi antigravity-cli claude-code
```

`-g` 表示跨项目，不是所有客户端。Codex、Pi 和新版 AGY 可读取 `~/.agents/skills/`；Claude Code 建议显式指定 `claude-code`。安装后在对应客户端新开对话。共享的是技能文件，不是聊天记录。

</details>

## 第一次使用

在 Orca 里打开项目，新开一个 Codex 对话，先试试：

> $orca-link 看看这个项目能用哪些 Agent，推荐谁来评审代码。先别派单。

接下来直接说你想让谁做什么。如果没有自动触发，在 Codex 里加上 `$orca-link`，其他客户端可从技能菜单选择。

| 想做什么 | 直接说 |
| --- | --- |
| 查原因 | 让 Pi 查退款失败的日志，只回报位置和结论。 |
| 设计 | 请 Codex 设计退款幂等方案，先别改代码。 |
| 实现 | 让 Pi 按定稿实现，只改退款模块，补重复请求测试。 |
| 评审 | 请 AGY 检查刚才的改动，重点看并发退款。 |
| 换对话继续 | 找回昨天做退款的 Pi，先确认是哪项任务，不要接管。 |

实际派单前，主控需能调用 Orca CLI，执行者需已安装并登录。保留 Orca 自带的 `orchestration` 技能。派单会向目标提供商发送任务内容，可能消耗额度。

## 42 秒演示：两项任务并行，换对话继续

![两个 Codex 对话分别委托收款和退款，新对话找回原 Pi，33 项测试通过](assets/demo-zh.gif)

真实会话日志重绘，非桌面录屏。00:21 开始续接：原主控已空闲，用户明确授权接管，未提供旧会话 ID。

## 常见问题

- **找不到原任务？** 给出功能名、文件名或旧回执。同名任务先核对，不要按最新标签猜。原会话能否恢复取决于 Orca 和执行者状态。
- **想设置默认模型？** 直接说“查看 Pi 支持的模型，先别改配置”。见[模型配置与任务查找](references/lookup.md)。
- **更新或卸载？** 全局安装用 `npx skills update orca-link -g` 或 `npx skills remove orca-link -g`。手动软链接安装则更新原仓库，不用重复安装。
