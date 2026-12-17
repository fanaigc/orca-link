# Orca Link

[简体中文](README.zh-CN.md) · [Read the skill](SKILL.md) · [Contribute](CONTRIBUTING.md) · [MIT License](LICENSE)

**Delegate to a coding agent in Orca. Pick up with the same worker from a new chat.**

![Two Codex chats delegate charges and refunds in parallel. New chats resume the same Pi workers and verify 33 tests.](assets/demo.gif)

**42-second replay** · 00:00 Delegate in parallel → 00:14 Return a fix → 00:21 Resume in new chats → 00:35 Verify

Reconstructed from real Orca CLI and Pi session logs, not a desktop recording. Prompts and commands are abbreviated and identifiers anonymized. The new chats named each feature and authorized the transfer without pasting session IDs.

Start in any chat that can load this skill and use the Orca CLI. Advice never dispatches. Explicit choices take precedence. In an active conversation, repeated failures, risky decisions or tight limits can prompt a single suggestion. Say “stop suggesting” to mute it. No background monitoring.

Orca Link is an independent [Agent Skill](https://agentskills.io/specification) for [Orca](https://orca.dev/). It turns your decisions into a focused task, picks up the right worker on follow-up, and checks what actually changed. Orca's [orchestration](https://orca.dev/docs/cli/orchestration) handles workers, workspaces, questions and completion messages. No additional daemon, gateway or API key for the skill.

## First run

[Install](#install) · [Preview](#try-it-without-sending-code) · [Resume](#resuming-parallel-tasks) · [Troubleshoot](#when-something-doesnt-work)

Open a project in Orca. Your coordinator needs CLI access; the target agent must be installed and signed in. Only the coordinator needs this skill. No model profile is required. Start in a practice project: sending work shares task content with the target provider and may consume quota.

| Say | Expect |
| --- | --- |
| “Preview a refund handoff to Pi. Don't send.” | Scope and acceptance checks, no message |
| “Have Pi implement idempotent refunds. Only touch refunds; test duplicate requests.” | One writer. A receipt is not acceptance. |
| “Same Pi, add a cross-merchant test.” | A delta to the original task, not the entire conversation |

## Try it without sending code

After [installation](#install), paste this into the coordinator chat. The examples use Codex's `$orca-link` syntax; other clients can select the skill by name.

> $orca-link Preview only, don't send. We decided to fix duplicate orders on the server, not by disabling the checkout button. Request IDs repeat across merchants. Keep the mobile API unchanged. What would you ask Pi to do?

**The important part of the resulting brief:**

> Scope retries to (merchant, request ID). Two attempts from merchant A with ID 42 return one order. Merchant B can still create its own order with ID 42. Keep the mobile API unchanged. Report the changed files and test results.

No worker should start. The example shows the difference between passing along a topic and passing along a decision. **Preview is a prompt, not an Orca CLI flag.**

## Install

The **coordinator** is the agent you talk to. A **worker** is an agent it asks to do a task. Only the coordinator needs Orca Link.

1. Download or clone this project. If you unpacked a ZIP, rename the extracted directory to `orca-link`. Open a terminal in the directory containing `SKILL.md`.
2. Choose **one** method: copy that directory into your client's skill folder, or link it with the commands below on macOS / Linux for clients that discover `~/.agents/skills/`.
3. Reload skills or open a new coordinator chat. Look for **Orca Link** and try the preview above. Natural-language selection depends on the client.

```sh
mkdir -p "$HOME/.agents/skills"
ln -s "$PWD" "$HOME/.agents/skills/"
```

The resulting path should be `~/.agents/skills/orca-link/SKILL.md`. If it already exists, inspect the installation rather than overwriting it. Check client-specific skill directories (such as `~/.codex/skills/` or `~/.claude/skills/`) if your client does not discover `~/.agents/skills/` directly.

**Keep Orca's official `orchestration` skill intact:** do not delete or disable it during installation. Dispatched workers rely on `orchestration` (`ask`, `worker_done`), and `orca skills update` restores bundled skills. To make natural-language delegation route through Orca Link first without auto-triggering workers on ordinary coding, add two lines to your global `AGENTS.md` or `CLAUDE.md`:

```markdown
- Default to working locally here; only when I explicitly name another agent (or ask for capacity/recovery) load `orca-link` first before calling raw `orchestration`.
- If you are a dispatched Orca worker (prompt has Task/Dispatch IDs), follow your brief and `orchestration` directly.
```

- **Update:** update the linked checkout, or refresh the copied folder. Reload the client.
- **Uninstall:** remove only the link you created or the installed copy, not the source checkout. This does not stop running Orca workers.

## When to use it

For a small fix, stay in the current conversation. Use Orca Link for a second opinion, a bounded handoff, or a follow-up from another chat. Official skills run the work; Orca Link helps specify scope, writer, continuity and acceptance. It does not unlock models or guarantee lower costs.

## Four-role workflow and shared spec

Speak naturally in one sentence; Orca Link applies only the requested single-step role guide (never auto-chaining) and stores shared blueprints under `~/.cache/orca-link/<project>/tasks/<key>/arch.md` (zero git dirt, readable across worktrees; explicit project paths override it):

- [explore](references/roles/explore.md) — “Have Pi inspect `logs/error.log`.” Read-only, bounded paths, no raw log dumps, returns compact `path:line` findings.
- [architect](references/roles/architect.md) — “Have Codex design the architecture.” Read-only on code, writes a blueprint with interface contracts and 2-3 executable counterexamples to the shared spec.
- [review](references/roles/review.md) — “Have AGY evaluate this architecture (or current diff).” Read-only, reads the shared spec or diff with no suggested verdict, bounded for fast return.
- [implement](references/roles/implement.md) — “Have Pi implement the agreed plan.” Single writer reading the finalized spec (superseded ideas removed), runs focused checks, verified via diff and counterexamples; tiny 1-2 file edits stay local in a warm coordinator session.

Works in both directions: strong coordinator → specialist reviewer/implementer, or budget coordinator (e.g. DeepSeek) → strong architect + optional same-Dispatch final diff review.

For each new design add `--new-task` to the architect role query. Keep `sharedArch.task` in the Orca brief; pass `--task KEY` to reuse `tasks/KEY/arch.md` across linked Git worktrees. No key selects legacy arch.md. Non-Git folders use their real path; old linked-checkout files remain accessible by explicit path.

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

## Use it in a project

For real delegation, open the project in Orca and start the coordinator **inside that workspace** (for example, run `codex` in its terminal). Use an Orca build with `skills get orchestration` and supervised workers. Installing a skill alone doesn't connect a standalone desktop chat to Orca's mailbox.

Sign in to the worker CLI you plan to use. Pi, AGY and Grok are examples, not required providers.

| Intent | Say this to the coordinator |
| --- | --- |
| First live test | “Ask Pi to review the current diff against our plan. Read only. Report one reproducible issue or explain what's untested.” |
| Implement | “Send the agreed plan to Pi. Only change the order service and tests. Check the result yourself.” |
| Continue | “Ask the same Pi worker to cover retries after a timeout. Don't start a second implementation.” |
| Compare | “Have AGY and Grok independently compare the two designs. No edits. Resolve disagreements against our requirements.” |
| Stay local | “Do this yourself. Don't delegate.” |

To opt in for a project without changing any global settings, tell the coordinator:

> In this project Pi may handle independent coding and tests. Keep small edits and design decisions here. If Pi explicitly runs out of quota, finish the remaining work yourself.

**What to expect:** A worker receives the brief and can access its assigned workspace, not the coordinator's full conversation. A follow-up tracks the latest matching Orca Dispatch and checks its new receipt; session recovery depends on the worker and Orca. The coordinator distinguishes a delivered prompt, a completed task and verified changes in your checkout.

## Who verifies what

Prefer the simplest conforming change. Run focused checks while iterating; for high risk or failures [verify with counterexamples](references/verify.md). For instance, if a changed amount is rejected for request 42, retrying the original amount must still return the original order. When feasible, deliberately overwrite the order on conflict in an isolated copy and confirm the test catches it. Never inject faults into the working tree. Return changes, commands, results, the strongest counterexample and gaps rather than full logs.

The coordinator checks the actual scope and independently verifies the highest-risk claim, digging deeper if needed. This division of work does not guarantee token savings. Measure coordinator uncached input, cached input and output separately from worker usage.

## Resuming parallel tasks

Give charges and refunds distinct task titles and non-overlapping files. In a new conversation, try:

> $orca-link Find the Pi that implemented idempotent refunds here. Show the match without taking over.

Then: “The old coordinator is idle. Transfer only refunds to this chat and ask the original Pi for a cross-merchant test.” Binding changes Run ownership and can unbind other Runs from this chat. If the owner is active, delivery uncertain or the match ambiguous, verify before sending. Use separate chats for concurrent coordinators.

**No match?** Provide a feature name, module path or prior receipt. The helper checks up to ten worker records and four Runs in the current workspace. It matches task title fragments without conversation indexing. Pagination, branches, duplicate names or other checkouts may require more evidence. A record does not guarantee a live session.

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
