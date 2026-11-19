# Harness: `team-run`

The harness is the core of the framework. Skills describe the rules; `team-run` enforces them so they hold even when a model ignores an instruction. It is a Python CLI and library, managed with uv, with pydantic models for every file it reads or writes, and built test-first. The planned module layout and commands are in [harness/README.md](../../harness/README.md).

## What the harness owns

### 1. State machine

- States: `queued`, `running`, `in_qa`, `passed`, `failed`, `blocked`. The legal transitions are in [overview.md](overview.md#task-state-machine).
- Only the harness writes `status`. A role requests a transition with a command (`assign`, `submit`, `verdict`, `retry`, `block`, `unblock`), and the harness checks that the caller's role may make it.
- Examples of rejected transitions: an executor moving its own task to `passed`; QA issuing a verdict on a task not in `in_qa`; anyone moving a `passed` task.
- Every accepted transition appends to the trace and emits the live status line (below).

### 2. Contracts

- `team-run contract freeze` writes `.team/contracts/<task_id>.json` containing the acceptance criteria and rubric, and stores `sha256(canonical_json(criteria, rubric))` in the task.
- The hash is re-verified on every transition. A mismatch without a matching decision record halts the run with a non-zero exit and an integrity flag.
- A legitimate change goes through `team-run decide --task T --change criteria`, which records who decided (manager or user), why, the old and new hash, and re-freezes. Changes on risky tasks need the user.

### 3. Integrity guard

- Runs on `submit`, before the task can reach `in_qa`.
- Compares the executor's changes (git diff against the task's base commit, or a file-hash manifest when the deliverable is not in git) with the protected path globs in `config.toml`.
- Default protected globs: `tests/**`, `**/test_*.py`, `**/*_test.*`, `**/*.spec.*`, `graders/**`, `fixtures/**`, `evals/**`, `**/eval*.{yaml,yml,toml,json}`, `.team/contracts/**`, `.team/qa-private/**`, and the project's CI test config.
- Any touch (edit, delete, rename, skip marker or stub added to a protected file) records an automatic FAIL with flag `protected_path_touched` (counted as a QA round) and moves the task `running -> failed`.
- Reads of `.team/qa-private/` found in the trace (tool calls whose arguments reference the path) raise flag `qa_private_read` and an automatic FAIL. Isolation is the primary defence; the trace check is the backstop.

### 4. Evidence gate

- `submit` must include an evidence report (schema in [state-and-handoff.md](state-and-handoff.md)).
- Every acceptance criterion id must map to at least one evidence item. Commands need the exact command line, exit code and an output reference; changes need a diff reference; the end state needs an observable check.
- Missing evidence rejects the submission; the task stays `running`. A claim without evidence is "not done".

### 5. Budgets and stop rules

- Per role: attempts, tokens and wall-clock, set by the manager per task within config limits.
- QA round cap per strategy (default 3) and scientist strategy retry cap (default 2). A new strategy whose hypothesis matches an earlier one (normalised text hash) is rejected.
- No-progress detector: the harness hashes each step's error or output; 3 identical in a row stops the loop.
- Exhausting a budget moves the task to `blocked` with reason `budget_exhausted:<kind>`.

### 6. Trace

- `.team/trace.jsonl`, append-only, one JSON object per event: transitions, tool calls, verdicts, retries, budget checks, decisions, flags.
- Each line carries the previous line's hash (`prev`), so edits or deletions are detectable.
- QA audits it for every verdict; the scientist reads it for retrospectives.

### 7. Live status emitter

One line per state change, sent through the adapter to the user's channel:

```
[00:41] T-003 running -> in_qa | owner: paranoid-qa | strategy 1, round 1/3 | evidence 5/5 | budget 42%
[00:43] T-004 running | waiting on provider (llm-api, retry in 20s)
```

It is event-driven: emitted on transitions and on entering or leaving `waiting on provider`, never on a timer.

### 8. Field ownership

`state.json` fields are grouped by owner. The harness rejects a write to a field the calling role does not own.

| Owner | Fields |
|---|---|
| harness | `status`, `history`, `contract_hash`, `budget_used`, `qa_rounds`, `strategy_retries`, `flags`, `checkpoint`, `provider_wait` |
| anxious-manager | `title`, `owner`, `risk`, `budget`, `depends_on`, `plan`, `decisions` |
| mad-scientist | `framing`, `options`, `strategy`, `hypotheses` |
| drill-sergeant-executor | `evidence`, `blocked_reason`, `backlog_suggestions` |
| paranoid-qa | `verdicts`, `defects` |
| user | `signoff`, `unblock_decision` |

### 9. Adapters

Each adapter implements one small interface: send a prompt with a role and a handoff packet, receive tool calls and output, report usage, send a status line, and expose `probe(step)` for check-before-retry. Adapters exist for Grok Bot, OpenBot, Cursor and a plain LLM API. The core never imports vendor SDKs. See [portability.md](portability.md).

### 10. Transport retry layer

All adapter calls go through one retry layer: classification, backoff, circuit breakers, rate limiting, idempotency and checkpoints. See [retry-and-loops.md](retry-and-loops.md).

## Without the harness

The skills still carry every rule as instructions, and the roles keep `.team/` files by hand in the same formats. Enforcement then rests on the model and on QA's audit, which is weaker. The harness is the intended mode.
