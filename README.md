# Orca Link

[简体中文](README.zh-CN.md) · [Read the skill](skills/orca-link/SKILL.md) · [Contribute](CONTRIBUTING.md) · [MIT License](LICENSE)

**Delegate work between coding agents in [Orca](https://orca.dev/) and pick up with the same worker from a new chat.**

> Ask Codex to design a refund API → have Pi implement it → open a new chat and ask the same Pi to test concurrent requests.

## Install once for all projects

Run in an Orca terminal with Git and Node.js 22.20+ (Python 3.10+ recommended for quota, model profile, and recovery helpers):

```sh
npx skills add fanaigc/orca-link -g
```

See **Additional agents**? Clients listed under **Universal** are already covered. Press Space to toggle extra clients, then Enter to confirm.

Note: `npx skills` runs [skills.sh](https://skills.sh/fanaigc/orca-link/orca-link) security audits. If an audit shows a notice because Orca Link inspects local history metadata or delegates via Orca CLI, review the full report before confirming.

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
| Recommend | Check who has quota and recommend who should handle the refund design. Do not send anything. |
| Investigate | Have Pi check the refund failure logs. Return locations and findings only. |
| Design | Ask Codex to design idempotent refunds. No code changes yet. |
| Review spec | Ask AGY for a deep review of the refund plan, focusing on concurrency. Suggestions only. |
| Revise | I accept the second suggestion. Have the same AGY apply it to the original plan. |
| Implement | Have Pi implement the agreed plan in refunds only. Test duplicate requests. |
| Review diff | Ask AGY to review the uncommitted refund diff for race conditions. Read only. |
| Resume in a new chat | Find yesterday’s Pi refund task. Show me the match before taking over. |
| Configure models | Show my configured models and live models for AGY, then update its deep profile. |

Questions, investigations and reviews stay read-only and return messages. A design for handoff goes into one shared spec—your named document or the local cache, verified by revision hash. Asking a reviewer to revise it switches that same worker to spec scope. You can also skip the spec and delegate coding directly.

Only the coordinator needs Orca Link and access to the Orca CLI. Install and sign in to the worker you want to use. Delegation shares task content with its provider and may consume quota.

**No configuration required for ordinary work.** Write modes (`readonly`, `spec`, `code`) and model tiers (`default`, `deep`) are independent: say “Have AGY do a deep read-only investigation”, then “Have the same AGY fix it and add tests”—the follow-up reuses the original session. To customize tiers, ask your coordinator to inspect or edit [model profiles](skills/orca-link/references/lookup.md) (`~/.config/orca-link/models.json` or project `.orca-link.json`); it validates models and effort levels live against Orca.

## 40-second demo: design, review, implement, resume across chats

![Orca Link workflow: Codex designs a shared refund spec, AGY reviews read-only then revises it, Pi implements it, and a new chat recovers the same Pi without session IDs.](assets/demo.gif)

Animated workflow walkthrough based on Orca Link’s protocol: quota-aware delegation, read-only review switching to spec revision, revision-pinned implementation, and permissioned cross-chat takeover after the original coordinator goes idle—without pasting session IDs.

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

Note: `-a` values are `npx skills` targets for the coordinator. Worker IDs used in Orca CLI and model profiles (such as `codex`, `pi`, `antigravity`, `claude`, `grok`) come from `orca agent installed`.

</details>

[Model profiles and task lookup](skills/orca-link/references/lookup.md) · [skills commands](https://github.com/vercel-labs/skills/blob/main/docs/commands.md)
