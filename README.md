# Orca Link

[简体中文](README.zh-CN.md) · [Read the skill](SKILL.md) · [Contribute](CONTRIBUTING.md) · [MIT License](LICENSE)

**Delegate work between coding agents in [Orca](https://orca.dev/) and pick up with the same worker from a new chat.**

> Ask Codex to design a refund API → have Pi implement it → open a new chat and ask the same Pi to test concurrent requests.

## Install once for all projects

Run in an Orca terminal with Git and Node.js 22.20+:

```sh
npx skills add fanaigc/orca-link -g
```

See **Additional agents**? Clients listed under **Universal** are already covered. Press Space to toggle extra clients, then Enter to confirm.

**Open a new chat in Orca and say:**

> Ask Pi to review the refund logic. Read only, no edits.

If the skill doesn’t activate, prefix your message with `$orca-link` in Codex or select Orca Link from your client’s skills menu.

## Update

A new GitHub version does not install itself. Run:

```sh
npx skills update orca-link -g
```

Then open a new chat. For removal and update checks, see the [skills commands](https://github.com/vercel-labs/skills/blob/main/docs/commands.md).

## More examples

**The agent you ask coordinates.** Swap any of the names below. Start anywhere; no step automatically launches the next one.

| Goal | Say |
| --- | --- |
| Investigate | Have Pi check the refund failure logs. Return locations and findings only. |
| Design | Ask Codex to design idempotent refunds. No code changes yet. |
| Review | Ask AGY to review the plan for concurrent refunds. Suggestions only. |
| Revise | I accept the second suggestion. Have the same AGY apply it to the original plan. |
| Implement | Have Pi implement the agreed plan in refunds only. Test duplicate requests. |
| Resume in a new chat | Find yesterday’s Pi refund task. Show me the match before taking over. |

Questions, investigations and reviews return messages. A design for handoff goes into one shared spec, in the document you name or the local cache. Asking a reviewer to revise it makes them the new author. You can also skip the spec and delegate coding directly.

Only the coordinator needs Orca Link and access to the Orca CLI. Install and sign in to the worker you want to use. Delegation shares task content with its provider and may consume quota.

**No configuration required for ordinary work.** Ask for a deep investigation
without granting edits, or have the same worker continue with just the changes.
Optional `default` and `deep` [profiles](references/lookup.md) apply to new
workers only. Existing role profiles remain supported.

## 42-second demo: parallel tasks, new chats, same workers

![Two Codex chats delegate charges and refunds. New chats resume the original Pi workers and verify 33 tests.](assets/demo.gif)

Reconstructed from real session logs, not a screen recording. At 00:21, new chats take over with permission after the original coordinators finish. No session IDs were pasted.

<details>
<summary>Want to target Claude Code or another agent?</summary>

Use `-a` to skip the agent picker. For Claude Code:

```sh
npx skills add fanaigc/orca-link -g -a claude-code
```

Replace `claude-code` with a name below, or specify several agents together, e.g. `-a codex pi`.

| Agent | `-a` |
| --- | --- |
| Codex | `codex` |
| Pi | `pi` |
| AGY (Antigravity CLI) | `antigravity-cli` |
| Cursor | `cursor` |
| Gemini CLI | `gemini-cli` |
| OpenCode | `opencode` |

</details>

[Model profiles and task lookup](references/lookup.md) · [skills commands](https://github.com/vercel-labs/skills/blob/main/docs/commands.md)
