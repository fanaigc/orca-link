# Role: Explore

- **Use for**: log inspection, caller tracing, or broad repo lookups without polluting coordinator context.
- **Placement & rights**: `--worktree current`; read-only, no code edits, no ownership transfer.
- **Brief rules**:
  - Bound searches to the named logs, modules, or directories; avoid repo-wide wandering.
  - Forbid pasting raw log excerpts or long code blocks into the reply.
  - Require a compact structured response: `path:line`, key timeline/findings, and open uncertainties.
- **Return**: absorb findings into the coordinator session and stop; keep small follow-up fixes local in the coordinator's warm cache.
