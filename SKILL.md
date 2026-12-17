---
name: orca-link
license: MIT
description: >-
  Coordinate coding agents in Orca with role standards, local model profiles and
  quota-aware advice: explore logs/code, design architecture, review specs/diffs,
  implement features, inspect or configure local agent/model profiles, resume a
  prior worker or check capacity. 问问 Codex、让 AGY 评估/评审架构、让 Pi
  查日志/开发实现、查看/配置代理模型、让昨天那位继续、第二条退回、谁有额度。
  Use before raw orchestration whenever deciding who runs, preparing a brief, or
  verifying results. Not ordinary local coding.
---

# Orca Link

For a new blueprint use `--role architect --new-task` once. Keep the returned
`sharedArch.task` and path in the Orca task brief/receipt; use `--task KEY`
for every revision, review and implementation across checkouts. Recover the
key from the matching assignment, never the newest file. If ambiguous, ask.
No key means legacy arch.md (read only unless explicitly selected). Never
replace another task's file; one writer per key. Explicit user paths win.

The user directs from any chat. Reply in their language. A dispatched worker
follows its assignment, not this routing policy.

- Preview = draft in chat only. Advice/status = no dispatch. A decision (“用 B”)
  isn't permission to involve anyone. Honor named choices and refusals. Resolve
  “就它 / 第二条” against the current proposal and task, not the newest tab.
- Default to solving here. Suggest help once for a specific unresolved risk,
  repeated failure or capacity issue; “不用” dismisses it, “别提醒” mutes it.
  For live capacity, model checks or a missing receipt, see [lookup](references/lookup.md).
- Pick the smallest authorized action. Ask: one disputed choice, constraints and
  evidence; no edits. Investigate: bound the search; return locations, findings
  and uncertainty, not logs. Review: actual change and criteria, no suggested
  verdict. Advice never transfers ownership. No nested calls unless authorized.

## Send only what changes the outcome

Identify the latest decision, scope, exclusions, work to preserve and a test
that distinguishes correct from plausible-but-wrong. Prefer pointing to a
shared spec over rereading and rewriting it. Don't invent rules. Check local
evidence first; ask one precise question only if a consequential choice, target
or permission remains ambiguous. Never send secrets or entire histories.

Use Orca’s matching guide once per context (orca-cli for mail/handoff,
orchestration for tracked work; local:
--environment local). Verify project, sender and recipient. Suggest native switch
or handoff for a takeover with no report, question mail for an existing adviser,
or supervised orchestration for tracked work. Honor model/effort choices on new launches. Follow receipts; end the turn
after dispatch. Batch independent reads. No polling, redundant status messages or tool dumps.
If blocked, say what was sent; return any unsent brief and reason. Never silently substitute.

## Role dispatch (on demand, never auto-chained)

Roles (`explore`, `architect`, `review`, `implement`) are single-step standards,
never an automatic pipeline: run only the requested role, then stop and report.
Resolve local model profile, `sharedArch.path` and capacity in one read-only call:
`python3 scripts/status.py --worktree path:/absolute/project --role <role> [--agent <id>]`.
Load only the matching guide: [explore](references/roles/explore.md),
[architect](references/roles/architect.md), [review](references/roles/review.md),
or [implement](references/roles/implement.md). Explicit user model/effort/path
overrides config; follow-ups via an existing Dispatch keep the warm session's
model instead of cold-restarting. Keep tiny edits (1-2 files) in a warm
coordinator session; warn once about cache-miss overhead before cold-starting a
writer for trivial work (honor the user's choice; mute if told). To inspect
configured/installed agents or list an agent's live models (read-only, no
dispatch), use `scripts/config.py show` / `models`. Only edit local profiles
(`scripts/config.py set/unset/init`) when the user explicitly asks; never
silently bypass live verification (`--no-verify` needs explicit user consent).
See [lookup](references/lookup.md).

## Keep one writer per scope

Ask for the simplest conforming change, focused tests during edits and relevant
project checks before return. Preserve unrelated edits; no commits or pushes
unless requested. For risky changes or a failed check, use [verification](references/verify.md).
Check actual scope and independently test the riskiest claim, read-only. Report
evidence and gaps briefly. Delivered ≠ completed ≠ verified.

For cross-chat continuation read [recovery](references/lookup.md) first. Give
new tasks distinctive titles with the feature name. Use `--recover FEATURE`;
verify the original writer, not tab order. If fenced on an authorized transfer,
check delivery and use native run-use before retrying; never displace a live owner.

Keep project, decision, owner, Run, latest Dispatch/session and pending step in
context. On follow-up send just the delta and evidence to the matching Dispatch
or verified session. Track the new receipt and followUpOf, not a permanent ID.
Reject stale results. Restore missing context only as needed; disclose a restart.
A timeout or 429 is not proof of exhaustion. Verify the writer stopped and inspect
edits before transferring only remaining work to an explicitly authorized successor.
