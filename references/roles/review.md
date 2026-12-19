# Role: Review

- **Use for**: adversarial review of an architecture spec or actual code diff (prefer a different model family from the author when recommending).
- **Placement & rights**: `--worktree current` so uncommitted files and shared specs are visible; strictly read-only, no code or spec edits, no ownership transfer.
- **Brief rules**:
  - Point directly to `sharedArch.path` (or explicit spec path) or the actual changed scope (committed + uncommitted + new files).
  - Never include a suggested verdict.
  - Bound reading to the target spec/diff and directly relevant interfaces so the review returns quickly without expiring coordinator cache.
- **Required deliverable**: prioritized concrete flaws/defects, reproducible reasoning or counterexamples, concrete alternatives, and untested gaps.
- **Return**: settle decisions with the user, then have the authorized blueprint writer (coordinator or architect) update the shared architecture file in place and remove superseded proposals so downstream roles see only the finalized truth (the reviewer stays read-only).
