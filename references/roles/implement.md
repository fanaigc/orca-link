# Role: Implement

- **Use for**: coherent multi-file or multi-iteration implementation and test loops under a single writer.
- **Granularity check**: if the edit is tiny (1-2 files, a few lines) and the coordinator already holds warm context, note once that staying local avoids cold-start and cache-miss overhead unless the user still wants delegation (mute if dismissed).
- **Placement & continuity**: default `--worktree current` when the coordinator waits; use `new-child` only for parallel non-overlapping work or dirty-tree isolation. On follow-up to the same worker, send deltas to the existing Dispatch rather than cold-restarting just to swap models.
- **Brief rules**: point to the finalized shared architecture file (exclude superseded designs and debate), explicit scope, exclusions, work to preserve, and executable acceptance/counterexample checks.
- **Worker rules & return**: ask for the simplest conforming change, focused tests while iterating, relevant project checks before return, preserved unrelated edits, and no commits/pushes unless requested. Verify the actual diff and run the riskiest counterexample per [verification](../verify.md); batch confirmed defects into one follow-up to the same Dispatch (regression test first, then fix).
