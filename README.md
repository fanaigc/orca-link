# Orca Link

[简体中文](README.zh-CN.md) · [Read the skill](SKILL.md) · [Contribute](CONTRIBUTING.md) · [MIT License](LICENSE)

**Delegate work between coding agents in [Orca](https://orca.dev/) and pick up with the same worker from a new chat.**

> Ask Codex to design a refund API → have Pi implement it → open a new chat and ask the same Pi to test concurrent requests.

## Install once for all projects

Run in an Orca terminal with Git and Node.js 22.20+:

```sh
npx skills add fanaigc/orca-link -g
```

If prompted, select the agents you use. **Open a new chat in Orca and say:**

> Ask Pi to review the refund logic. Read only, no edits.

If the skill doesn’t activate, prefix your message with `$orca-link` in Codex or select Orca Link from your client’s skills menu.

## More examples

| Goal | Say |
| --- | --- |
| Investigate | Have Pi check the refund failure logs. Return locations and findings only. |
| Design | Ask Codex to design idempotent refunds. No code changes yet. |
| Implement | Have Pi implement the agreed plan in refunds only. Test duplicate requests. |
| Review | Ask AGY to review the diff for concurrent refund bugs. |
| Resume in a new chat | Find yesterday’s Pi refund task. Show me the match before taking over. |

Only the agent you delegate from needs Orca Link and access to the Orca CLI. Install and sign in to the worker you want to use. Delegation shares task content with its provider and may consume quota.

## 42-second demo: parallel tasks, new chats, same workers

![Two Codex chats delegate charges and refunds. New chats resume the original Pi workers and verify 33 tests.](assets/demo.gif)

Reconstructed from real session logs, not a screen recording. At 00:21, new chats take over with permission after the original coordinators finish. No session IDs were pasted.

<details>
<summary>Claude Code or another agent can’t find Orca Link?</summary>

Skip this if the skill already works. If **Claude Code** doesn’t detect the shared installation, link it on macOS or Linux without downloading it again:

```sh
src="$HOME/.agents/skills/orca-link"
dest="$HOME/.claude/skills"
test -f "$src/SKILL.md" && mkdir -p "$dest" &&
  test ! -e "$dest/orca-link" && ln -s "$src" "$dest/orca-link"
```

For another agent, replace only `.claude/skills` in `dest` with the path below. Keep `$HOME/`. Don’t overwrite an existing folder or link. Open a new chat afterwards.

| Agent | Fallback directory (relative to your home) |
| --- | --- |
| AGY (Antigravity CLI) | `.gemini/config/skills` |
| Cursor | `.cursor/skills` |
| Grok CLI | `.grok/skills` |
| Windsurf | `.codeium/windsurf/skills` |
| Qwen Code | `.qwen/skills` |
| Trae | `.trae/skills` |

</details>

[Model profiles and task lookup](references/lookup.md) · [Updates and removal](https://github.com/vercel-labs/skills/blob/main/docs/commands.md)
