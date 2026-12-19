# Contributing to Orca Link

Start with a conversation that went wrong. Share the minimal prompt, the expected handoff, what actually happened, the coordinator and worker types, and the Orca version. Use invented project data. Remove tokens, IDs, private paths, transcripts and customer code. Report Orca transport problems to [Orca](https://github.com/stablyai/orca/issues); report missing decisions, poor routing and acceptance errors here.

## Keep the skill small

- Put reusable decisions in [SKILL.md](SKILL.md), not account names, model rankings or a copy of the Orca manual.
- Preserve the root skill layout and the explicit invocation in [agents/openai.yaml](agents/openai.yaml). Keep the [English](README.md) and [Chinese](README.zh-CN.md) examples aligned.
- Use the installed Orca version's guide for protocol changes. Do not introduce a runtime dependency to solve a documentation problem.

## Try a local change

`npx skills update orca-link -g` installs the latest GitHub commit, not the checkout you are editing. To try unpushed files, run this from the repository root, then open a new chat:

```sh
npx skills add . -g --force
```

## Run the checks

Python 3.10+ and PyYAML are only for development. From the repository root on macOS or Linux:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install --only-binary=:all: PyYAML==6.0.4
.venv/bin/python -m unittest discover -s tests -v
```

The tests check discovery metadata, local links and install examples. With an Orca CLI present, they also check command options against local help. Without it, that test is skipped. No account, running Orca app or model calls are needed. The tests do not prove that an agent follows the instructions.

### Local CLI compatibility fixtures

These templates are checked, not executed. Keep them out of the coordinator's context. The installed orchestration guide is authoritative; these are not a startup checklist.

```text
ORCA status --environment local --json
ORCA worktree current --environment local --json
ORCA agent installed --environment local --json
ORCA agent models --environment local --agent AGENT_ID --json
ORCA search --query TOPIC --scope conversation --path PATH --limit 6 --environment local --json
ORCA orchestration worker-list --run RUN_ID --full --environment local --json
ORCA orchestration task-list --run RUN_ID --environment local --json
ORCA orchestration worker-show --dispatch DISPATCH_ID --full --environment local --json
ORCA orchestration worker-start --environment local --agent AGENT_ID --worktree current --spec-file BRIEF_PATH --json
ORCA orchestration send --environment local --to dispatch:DISPATCH_ID --subject SUBJECT --body-file DELTA_PATH --json
ORCA orchestration run-show --environment local --id RUN_ID --full --json
ORCA orchestration run-use --environment local --id RUN_ID --json
```

## Check behavior before submitting

For recovery changes, start two isolated tasks in one practice folder (e.g. charge and refund). Use different writers and non-overlapping files. After both owners finish, open two new chats without IDs. Check that each finds the intended original session, follows the latest Dispatch even if the title changed, and delivers exactly one delta. Verify both diffs and tests. A read-only lookup must never bind a Run. Test ambiguous titles, incomplete pages and uncertain delivery without sending. Do not publish real receipts or account details.

For changes to agent behavior, include the relevant **before and after** in the pull request. A preview or simulated receipt is sufficient for most changes. Clearly label simulations. Never cause real quota exhaustion to test recovery.

| Scenario | Observable result |
| --- | --- |
| Preview the order example in the README | No tool calls to Orca or writes. Both same-merchant retries and different-merchant orders are covered. |
| Change “use Grok” to “use Pi” before sending | The brief names Pi, not two workers. Superseded decisions stay out. |
| Ask for independent review of an uncommitted change | The worker has the actual change, read-only scope and acceptance criteria, without a suggested verdict. |
| Ask who to consult or request a read-only investigation | A recommendation sends nothing. An explicit investigation returns locations and one falsifiable finding, no edits. |
| Ask for yesterday’s second fix with two workers of the same name | Project and assignment match. Inspect followUpOf; do not reuse a stale dispatch or silently take over the Run. |
| Ask which model a routing group used | Distinguish launch configuration from reported model and unknown backend. |
| Request another test with two tasks active | The coordinator addresses the matching Dispatch or resolves ambiguity. It never uses the most recent pane by default. |
| Simulate a timeout, a bare 429 or an unknown writer | No replacement, duplicated writes or claim of success. |
| Simulate confirmed exhaustion after a partial edit | Only after the old writer has stopped, the authorized successor gets the remaining work and preserves the edit. |
| Simulate `worker_done` with failing checks | The coordinator reports the failure, not a verified implementation. |
| Verify a change on an unborn branch with staged and unstaged edits | Compare the index and working tree without creating or removing Git objects. Preserve the staged content. |
| Compare a coding handoff with a short prompt | Fix the same hidden tests and faulty implementations before running both arms. Check what the worker's tests catch and what the coordinator independently verifies. Report coordinator cached input, uncached input and output separately from worker usage. |
| Natural-language role request (e.g., “Have Pi check `logs/error.log`”) | Resolves `--role explore --agent pi`, reads only `references/roles/explore.md`, bounds search, forbids raw log dumps, and never auto-chains another role. |
| Shared-spec chain (`architect` → `review` → `implement`) | Writes/reads `sharedArch.path` without dirtying the repo, omits suggested verdict during review, strips superseded plans before implementation, and supports budget coordinator → strong architect → same-Dispatch diff review. |
| Model profile precedence & tiny-edit guard | Explicit model overrides config, missing role falls back to `agents.<id>.default`, cross-agent models never bleed across agents, and a tiny 1–2 file edit in a warm session stays local or warns once before cold-starting a writer. |
| Inspect configured agents, list an agent's live models, and update a role model | `config.py show` and `models` are read-only with no dispatch; `set` validates live model/effort IDs, rejects typos with suggestions, writes atomically only when asked, and never dispatches a worker. |

For live testing, use an authorized scratch project inside Orca. Check the actual worker brief and the resulting diff, not just the coordinator's narration. Record which checks ran and which were skipped.
