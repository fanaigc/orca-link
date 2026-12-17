# Orca Link

[简体中文](README.zh-CN.md) · [Read the skill](SKILL.md) · [Contribute](CONTRIBUTING.md) · [MIT License](LICENSE)

**Install Orca Link in the coding agent you talk to, not as an Orca plugin.** If you use Codex in [Orca](https://orca.dev/) to delegate to Pi, only Codex needs the skill. You can pick up with the same Pi worker from a new chat.

## Quick start

**1. Check the prerequisites.** Install Orca, Git and Node.js (with `npx`). The agent you talk to must support Agent Skills and have access to the Orca CLI. Before delegating to Pi or another agent, install that tool and sign in.

**2. Install once from any terminal.** No need to open a project folder or change Orca settings.

```sh
npx skills add fanaigc/orca-link -g
```

If prompted, select the agent you give instructions to (e.g. Codex). `-g` makes the skill available across projects for your user. No `AGENTS.md` edits or model configuration required.

**3. Open your project in Orca and start a new Codex chat.** Try a preview first. This should not start Pi:

> $orca-link I want Pi to check whether duplicate requests could issue two refunds. Show me the brief first. Don’t send it.

Once you see the scope and acceptance checks, use plain language:

> Ask Pi to run that review. Read only, no code changes.

> Have the same Pi check what happens if both requests arrive at once.

If the skill doesn’t activate automatically, prefix your message with `$orca-link` in Codex or select Orca Link from your client’s skills menu. Keep Orca’s built-in `orchestration` skill enabled.

<details>
<summary>Project-only install, manual setup, updates and removal</summary>

- **One project:** run `npx skills add fanaigc/orca-link` without `-g` at the project root.
- **Without npx:** extract the [source ZIP](https://github.com/fanaigc/orca-link/archive/refs/heads/main.zip), rename the folder containing `SKILL.md` to `orca-link`, and place it in your client’s skills directory, e.g. `~/.agents/skills/orca-link/`.
- **Already using a symlink?** Keep it and pull updates in your checkout. Remove only the link to uninstall.
- **Global Skills CLI install:** update with `npx skills update orca-link -g` or uninstall with `npx skills remove orca-link -g`. Open a fresh chat afterwards.

</details>

## See it in 42 seconds

![Two Codex chats delegate charges and refunds in parallel. New chats resume the same Pi workers and verify 33 tests.](assets/demo.gif)

**42-second replay** · 00:00 Delegate in parallel → 00:14 Return a fix → 00:21 Resume in new chats → 00:35 Verify

Reconstructed from real Orca CLI and Pi session logs, not a desktop recording. Prompts and commands are abbreviated and identifiers anonymized. The new chats named each feature and authorized the transfer without pasting session IDs.

## Everyday use

Orca Link is an independent community skill. You choose who works and what they can change. It prepares the brief, locates the original worker and checks the result. [Orca’s native orchestration](https://orca.dev/docs/cli/orchestration) handles dispatch and reporting. Keep small edits in the current chat.

| Intent | Say this to the coordinator |
| --- | --- |
| First live test | “Ask Pi to review the current diff against our plan. Read only. Report one reproducible issue or explain what's untested.” |
| Implement | “Send the agreed plan to Pi. Only change the order service and tests. Check the result yourself.” |
| Continue | “Ask the same Pi worker to cover retries after a timeout. Don't start a second implementation.” |
| Compare | “Have AGY and Grok independently compare the two designs. No edits. Resolve disagreements against our requirements.” |
| Stay local | “Do this yourself. Don't delegate.” |

## Resuming parallel tasks

Give charges and refunds distinct task titles and non-overlapping files. In a new conversation, try:

> $orca-link Find the Pi that implemented idempotent refunds here. Show the match without taking over.

Then: “The old coordinator is idle. Transfer only refunds to this chat and ask the original Pi for a cross-merchant test.” Binding changes Run ownership and can unbind other Runs from this chat. If the owner is active, delivery uncertain or the match ambiguous, verify before sending. Use separate chats for concurrent coordinators.

**No match?** Provide a feature name, module path or prior receipt. The helper checks up to ten worker records and four Runs in the current workspace. It matches task title fragments without conversation indexing. Pagination, branches, duplicate names or other checkouts may require more evidence. A record does not guarantee a live session.

## Advanced usage

<details>
<summary>Roles and shared designs</summary>

## Four-role workflow and shared spec

Speak naturally in one sentence; Orca Link applies only the requested single-step role guide (never auto-chaining) and stores shared blueprints under `~/.cache/orca-link/<project>/tasks/<key>/arch.md` (zero git dirt, readable across worktrees; explicit project paths override it):

- [explore](references/roles/explore.md) — “Have Pi inspect `logs/error.log`.” Read-only, bounded paths, no raw log dumps, returns compact `path:line` findings.
- [architect](references/roles/architect.md) — “Have Codex design the architecture.” Read-only on code, writes a blueprint with interface contracts and 2-3 executable counterexamples to the shared spec.
- [review](references/roles/review.md) — “Have AGY evaluate this architecture (or current diff).” Read-only, reads the shared spec or diff with no suggested verdict, bounded for fast return.
- [implement](references/roles/implement.md) — “Have Pi implement the agreed plan.” Single writer reading the finalized spec (superseded ideas removed), runs focused checks, verified via diff and counterexamples; tiny 1-2 file edits stay local in a warm coordinator session.

Works in both directions: strong coordinator → specialist reviewer/implementer, or budget coordinator (e.g. DeepSeek) → strong architect + optional same-Dispatch final diff review.

For each new design add `--new-task` to the architect role query. Keep `sharedArch.task` in the Orca brief; pass `--task KEY` to reuse `tasks/KEY/arch.md` across linked Git worktrees. No key selects legacy arch.md. Non-Git folders use their real path; old linked-checkout files remain accessible by explicit path.

</details>

<details>
<summary>Model profiles and reasoning effort</summary>

## Optional local model profiles

The template is illustrative. Check model IDs locally. The copy command skips an existing file.

Zero-config works out of the box using each agent's own default model. To map roles (`explore`, `architect`, `review`, `implement`) and per-agent defaults/overrides locally, copy [config/models.example.json](config/models.example.json) to `~/.config/orca-link/models.json` (and optionally override per project in `.orca-link.json`):

```sh
mkdir -p "$HOME/.config/orca-link"
cp -n config/models.example.json "$HOME/.config/orca-link/models.json"
```

Discover valid local model IDs and supported `--effort` levels with `orca agent models --environment local --agent <id> --json`. Missing role keys fall back to `agents.<id>.default`; explicit user choices always win, and Dispatch follow-ups keep the warm session's model.

You can also handle inspection and editing conversationally through [scripts/config.py](scripts/config.py) (`show`, `models`, `set`, `unset`, `init`)—ask what agents are configured, ask which live models an agent exposes, and tell the coordinator which model/effort to save for a role or default. `status.py` stays strictly read-only, while `config.py` validates live model IDs and efforts against Orca before writing atomically only when asked:

```sh
python3 scripts/config.py show
python3 scripts/config.py models --agent codex
```

</details>

<details>
<summary>Verifying the result</summary>

## Who verifies what

Prefer the simplest conforming change. Run focused checks while iterating; for high risk or failures [verify with counterexamples](references/verify.md). For instance, if a changed amount is rejected for request 42, retrying the original amount must still return the original order. When feasible, deliberately overwrite the order on conflict in an isolated copy and confirm the test catches it. Never inject faults into the working tree. Return changes, commands, results, the strongest counterexample and gaps rather than full logs.

The coordinator checks the actual scope and independently verifies the highest-risk claim, digging deeper if needed. This division of work does not guarantee token savings. Measure coordinator uncached input, cached input and output separately from worker usage.

</details>

<details>
<summary>Checking capacity and past work</summary>

## Read-only lookup and limits

**Capacity and continuity:** The optional [read-only helper](scripts/status.py) needs Python 3.9+. Run `python3 scripts/status.py` from the skill directory for local installations and quotas. Add `--worktree path:/absolute/project` for project sessions. These queries never send work. Role lookup also checks capacity:

| Option | Result |
|---|---|
| `--recover refund` | Check task titles and follow-up chains in this project without binding or sending |
| `--find "order keys"` | Search the enabled Orca session index for this project and separately list recent workspace worker candidates; no automatic match |
| `--run run_…` | Match task titles to dispatches in a Run |
| `--dispatch ctx_…` | Check assignment, predecessor, liveness, reported model and launch preferences |
| `--role <role> [--agent <id>]` | Resolve role/agent model profile (`defaults` + `agents`), deterministic `sharedArch.path`, installation and quota in one call (`explore` / `architect` / `review` / `implement`) |

Results depend on Run scope, index and pagination. Keep titles and IDs private. No chat bodies or account records are printed. Partial failures retain usable sections and exit nonzero. Expired, stale (>15 min) or unmatched limits are unknown. A launch preference is not a routed backend; never infer Pi's model or balance from `group/…`. Compare capability, relevant context, extra spend and reset windows. Never sum across providers. See [lookup](references/lookup.md).

**Example:** “Have yesterday’s Pi find callers that depend on the old format. Locations and evidence only, no edits.” → “Return item two to the original author for a regression and fix.” Investigation never transfers edit rights. Check the latest receipt; clarify ambiguity, never silently rebind a Run.

</details>

## When something doesn't work

| Symptom | What to check |
| --- | --- |
| Skill not listed | Check the directory name and `SKILL.md` placement. Avoid duplicate copies. Reload the client. |
| `no_active_sender_terminal` | Start the coordinator inside the project's Orca terminal or supported chat. Don't borrow another pane's handle. |
| `consumer_fenced` | Check delivery and ownership before authorizing a transfer. Do not send twice. |
| `selector_not_found` | Open the correct repository or folder in Orca. Check the working directory, not the focused tab. |
| `runtime_access_denied` | The command couldn't reach Orca through its sandbox. Use the client's normal approval path; restarting Orca won't grant access. |
| Worker can't see the change | A new Git worktree may not contain your uncommitted edits. Verify the review target before dispatching again. |
| Timeout or 429 | Check the existing assignment. Neither proves that the worker stopped or that the account is out of quota. |

**Boundaries:** A live task can send context to another provider and use its quota. A read-only request is an instruction, not OS isolation. The skill does not change permissions, rotate accounts, guarantee cache reuse or run a scheduler.

[Orca CLI reference](https://orca.dev/docs/cli/reference) · [Official Orca skills](https://orca.dev/docs/cli/skills)
