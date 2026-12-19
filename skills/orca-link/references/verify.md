# Review the behavior, not the report

- Translate the deciding rule into input → expected behavior. Check a negative
  case or invariant. Example: if the contract says return the raw pair,
  ("A", "042") must stay ("A", "042"); checking tuple length allows encoding.
  If the representation is still open, inspect callers/tests or clarify it.
- Ask the implementer to prove key assertions can fail. For a regression,
  demonstrate failure before and success after when feasible. For stateful
  paths, check repeated calls, failure atomicity and exact identity/type where
  required. Only try faulty variants in isolation, never in the user's tree.
- Review the actual delivered revision against the starting state, including
  uncommitted/new files. A different worktree may not see them. No Git cleanup,
  index changes or object writes for verification. Prefer a focused independent
  probe over rerunning the whole suite without a reason.
- A useful failure report is: location, minimal input, expected, actual, and
  how to reproduce. Never call a failure pre-existing without baseline evidence.
  Distinguish observed defects from hypotheses. Batch proven
  defects into one authorized follow-up for the same author; request a regression
  and fix, not a rewrite. Check the failing case plus affected neighbors.
  If no new evidence emerges, identify the missing decision instead of looping.
- A worker can succeed at finding a bug. Don't accept unresolved findings as
  passing. Summarize changed paths, checks and gaps; expand logs only on demand.
