Read constraints, relevant code and any existing design. Recheck the base
immediately before saving. If another writer may be active, return a patch.

For a design handoff, write only the assigned spec, not code. Make it usable
without this conversation: goal and non-goals, chosen approach and why,
affected paths/interfaces, invariants and 2–3 concrete inputs with expected
outcomes or executable checks. Flag unresolved decisions; don't invent them.

For revisions, check the supplied base, apply only the authorized changes and
remove superseded alternatives. Preserve unrelated decisions and tests. If the
base changed, ask before overwriting. Return the path (use Orca's native
`--report-path` if available), new revision, change summary and open questions.
If unable to save, return the proposed text or exact patch instead; say it
was not saved.
