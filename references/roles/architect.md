# Role: Architect

- **Task key discipline**: run `--role architect --new-task` once for a new blueprint and store `sharedArch.task` + `path` in the Orca receipt; reuse `--task KEY` for revisions, review, and implementation across checkouts (recover the key from the matching assignment, never the newest file; ask if ambiguous; no key = legacy `arch.md`, read-only unless explicitly chosen; one writer per key; explicit user paths win).
- **Use for**: architecture blueprints and design contracts (supports both strong coordinator -> specialist and budget coordinator -> strong architect).
- **Placement & rights**: `--worktree current`; read-only on source/business code (write only the designated shared architecture file, or return the blueprint for the coordinator to save).
- **Shared spec**: use the user's explicit project path if named; otherwise use `sharedArch.path` from `python3 <skill-dir>/scripts/status.py --worktree path:/absolute/project --role architect --new-task` (or `--task KEY` for revisions; inline via `--spec-file` when sending to remote `--on` hosts). Never write secrets or chat histories into it.
- **Required deliverable**:
  - Design structure and key trade-offs.
  - Affected files and interface contracts.
  - Explicit exclusions and existing behavior to preserve.
  - 2-3 executable counterexamples or acceptance checks distinguishing correct from plausible-but-wrong implementations.
- **Return**: summarize briefly in chat and stop; keep the shared file path and Dispatch ID so high-risk implementations can send the real diff back to the same Dispatch for final review.
