# Orca Link

[简体中文](README.zh-CN.md) · [Read the skill](SKILL.md) · [Contribute](CONTRIBUTING.md) · [MIT License](LICENSE)

**Delegate work between coding agents in [Orca](https://orca.dev/) and pick up with the same worker from a new chat.**

> Ask Codex to design a refund API → have Pi implement it → open a new chat and ask the same Pi to test concurrent requests.

## Install

Orca Link is a skill for **the agent you talk to**, not an Orca plugin. If you use Codex to direct Pi, only Codex needs it.

Run this in your Orca project terminal (Git and Node.js 22.20+ required):

```sh
npx skills add fanaigc/orca-link -g
```

If prompted, select the client you delegate from. Omit `-g` to install only in the current project.

<details>
<summary>Want to delegate from Codex, Pi, AGY and Claude Code?</summary>

Use this command instead. Keep only the clients you want:

```sh
npx skills add fanaigc/orca-link -g -a codex pi antigravity-cli claude-code
```

`-g` means across projects, not every client. Codex, Pi and recent AGY versions can read `~/.agents/skills/`. For Claude Code, explicitly include `claude-code`. Start a fresh chat in each client. They share skill files, not chat history.

</details>

## First conversation

Open a project in Orca, start a new Codex chat and try:

> $orca-link Which agents are available for this project? Recommend a code reviewer. Don’t send anything yet.

Then say who should do what. If the skill doesn’t activate, prefix your message with `$orca-link` in Codex or select it from your client’s skills menu.

| Goal | Say |
| --- | --- |
| Investigate | Have Pi check the refund failure logs. Return locations and findings only. |
| Design | Ask Codex to design idempotent refunds. No code changes yet. |
| Implement | Have Pi implement the agreed plan in refunds only. Test duplicate requests. |
| Review | Ask AGY to review the diff for concurrent refund bugs. |
| Resume in a new chat | Find yesterday’s Pi refund task. Show me the match before taking over. |

To send work, the coordinator needs Orca CLI access and the worker must be installed and signed in. Keep Orca’s built-in `orchestration` skill enabled. Delegation shares task content with the target provider and may consume quota.

## 42-second demo: parallel tasks, new chats, same workers

![Two Codex chats delegate charges and refunds. New chats resume the original Pi workers and verify 33 tests.](assets/demo.gif)

Reconstructed from real session logs, not a screen recording. At 00:21, new chats take over with permission after the original coordinators finish. No session IDs were pasted.

## FAQ

- **Can't find a task?** Give a feature name, filename or receipt. Confirm ambiguous matches instead of guessing by tab order. Recovery depends on Orca and worker availability.
- **Want model defaults?** Try “Show me Pi’s models without changing my settings.” See [profiles and task lookup](references/lookup.md).
- **Update or uninstall?** For global installs, use `npx skills update orca-link -g` or `npx skills remove orca-link -g`. For a manual symlink, update the source checkout instead of reinstalling.
