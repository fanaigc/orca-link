---
name: orca-link
license: MIT
description: >-
  Coordinate coding agents in Orca from any client. Ask a specialist, investigate,
  design or revise a shared spec, review a diff, delegate coding, resume a worker
  across chats, recommend by quota or configure model profiles. 问问 Codex、
  让 AGY 深入分析/设计/评审、把第二条写回、让 Pi 按方案开发、刚才那位继续、
  昨天的任务、谁有额度、配置模型。Use before raw orchestration for delegation,
  not ordinary local coding.
---

# Orca Link

Any client can coordinate. Advice or preview sends nothing. Honor explicit
choices and limits; no silent switches, nested delegation or publishing.

Use Orca's matching orchestration guide once (orca-cli for untracked mail).
For a clear native request, skip helpers and extra files. Brief one worker per
write scope: goal, inputs, allowed changes, counterexample, acceptance and
expected return. Questions and reviews are read-only; investigate-and-fix is
one coding task. Preserve unrelated work. No secrets or histories.

Continue the verified original worker before choosing models. Match owner,
worktree, Run and latest Dispatch; send only the delta via `send --to dispatch:ID`,
explicitly replacing permissions after conflicting writes stop. Check `followUpOf`.
End the turn after delivery. Never poll or blindly resend.

On wake, `check` only if instructed; answer via `reply`. Match task and revision.
Verify actual changes and the riskiest claim together when safe, not just
`worker_done`. Report checks and gaps briefly in the user's language.

Only when needed: [profiles, quotas, shared specs, recovery](references/lookup.md)
for unspecified launch settings, provider adaptations, design handoffs or
uncertain identity/delivery; [deeper verification](references/verify.md) for disputes.
