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

The user directs from any chat; reply in their language. A dispatched worker follows its assignment, not this policy.

- **Authorization**: Preview = draft only; advice/status = no dispatch; a choice (“用 B”) isn’t permission to send. Honor named choices and refusals. Resolve “就它 / 第二条” against the current proposal and task, never tab order.
- **Default local**: Solve locally first; suggest help once for an unresolved risk, repeated failure, or capacity issue (“不用” dismisses, “别提醒” mutes). Keep tiny edits (1–2 files) in a warm session unless the user asks to delegate (warn once on cold-start cache-miss overhead; mute if told).
- **Smallest action**: Ask, investigate (`explore`), and review (`review`) are strictly read-only — no edits, no suggested verdict, no ownership transfer. No auto-chained pipelines or unauthorized nested calls. For live capacity or missing receipts, see [lookup](references/lookup.md).

## Send only what changes the outcome

Include only the latest decision, scope, exclusions, work to preserve, and a check distinguishing correct from plausible-but-wrong. Point to a shared spec rather than rewriting it; never send secrets or full histories.

Load Orca’s matching guide once per context (`orca-cli` for mail/handoff, `orchestration` for tracked work; local: `--environment local`). Verify project, sender, and recipient. Follow receipts and end the turn after dispatch — no polling or silent substitution. If blocked, report what was sent and return any unsent brief.

## Role dispatch (on demand, never auto-chained)

Run only the requested role (`explore`, `architect`, `review`, `implement`), then stop and report. Resolve profile, `sharedArch.path`, and capacity in one read-only call from the skill root:
`python3 <skill-dir>/scripts/status.py --worktree path:/absolute/project --role <role> [--agent <id>]`

For a new blueprint, pass `--role architect --new-task` once and keep `sharedArch.task` and path in the task receipt; reuse `--task KEY` for revisions, review, and implementation across checkouts (no key = legacy `arch.md`, read-only unless explicitly chosen; one writer per key; explicit user paths win).

Load only the matching guide: [explore](references/roles/explore.md), [architect](references/roles/architect.md), [review](references/roles/review.md), or [implement](references/roles/implement.md). Explicit user model/effort/path overrides config; follow-ups to an existing Dispatch keep the warm session’s model. Inspect or edit profiles via `<skill-dir>/scripts/config.py` (`show` / `models` read-only; `set` / `unset` / `init` only when explicitly asked; `--no-verify` requires explicit consent). See [lookup](references/lookup.md).

## Keep one writer per scope

Require the simplest conforming change, focused tests, and relevant checks; preserve unrelated edits; no commits or pushes unless requested. Independently verify actual changes and the riskiest claim per [verification](references/verify.md) — Delivered ≠ completed ≠ verified.

For cross-chat continuation, read [lookup](references/lookup.md) first. Give new tasks distinctive feature titles; recover with `--recover FEATURE` and verify the original writer, never tab order. Never displace a live owner; on `consumer_fenced`, verify delivery before `run-use`; send only the delta + evidence to the matching Dispatch and track `followUpOf`. A timeout or bare 429 proves neither exhaustion nor exit — verify stop and inspect partial edits before transferring remaining work to an authorized successor.
