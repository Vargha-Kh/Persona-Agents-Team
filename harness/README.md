# `team-run` harness (planned)

The harness is the core of the Persona Agents Team: it turns the protocol's rules into checks that run in code. **This folder holds the plan only; no code has been written yet.** Behaviour is specified in [docs/architecture/harness.md](../docs/architecture/harness.md) and [docs/architecture/retry-and-loops.md](../docs/architecture/retry-and-loops.md).

- **Language and tooling:** Python 3.12+, uv (project, lockfile, `uv run`), pydantic v2 for every model, pytest.
- **Shape:** a library (`team_run`) plus a CLI (`team-run`), installable with `uv tool install`.
- **Built test-first:** every rule gets a failing test before its implementation.

## Planned modules

| Module | Responsibility |
|---|---|
| `team_run.models` | Pydantic models: config, task, state, contract, handoff packet, evidence report, verdict, trace event, lesson entry |
| `team_run.state` | Load and save `state.json` atomically (write temp file, fsync, rename); field-ownership checks per role |
| `team_run.machine` | Task state machine: legal transitions, role permissions, counters (QA rounds, strategy retries) |
| `team_run.contracts` | Canonical JSON, SHA-256 hashing, freeze, verify, `decide` records |
| `team_run.integrity` | Protected-path globs, diff or manifest comparison, QA-private read detection in the trace |
| `team_run.evidence` | Evidence gate: criterion coverage and item completeness |
| `team_run.budgets` | Per-role attempts, tokens and wall-clock; no-progress detector; loop guards |
| `team_run.trace` | Append-only, hash-chained `trace.jsonl` writer and verifier |
| `team_run.status` | Status line formatting and emission through the adapter |
| `team_run.retry` | Error classifier, full-jitter backoff, server-hint parsing (`Retry-After`, rate-limit headers), per-call and per-run caps |
| `team_run.breaker` | Per-provider circuit breaker (closed, open, half-open) |
| `team_run.ratelimit` | Per-provider token bucket |
| `team_run.idempotency` | Idempotency keys, check-before-retry via adapter `probe`, checkpoints |
| `team_run.lessons` | Lesson entries, counters, merge and retire, promotion proposals, approved append to playbooks |
| `team_run.workspace` | Executor workspace without `qa-private/`; clean workspace for QA reruns |
| `team_run.adapters` | Adapter interface plus `grok_bot`, `openbot`, `cursor`, `llm_api` |
| `team_run.cli` | CLI entry point |
| `team_run.eval` | Benchmark runner for the three evaluation conditions |

## Planned CLI

| Command | Who | Does |
|---|---|---|
| `team-run init` | user | Create `.team/` with `config.toml`, empty state, trace and lessons |
| `team-run task add` | manager | Add a task (queued once its contract is frozen) |
| `team-run contract freeze <task>` | manager | Write and hash criteria and rubric; task becomes `queued` |
| `team-run decide <task> --change <what> --reason <text>` | manager or user | Logged change to a frozen contract, budget or plan; re-freezes |
| `team-run assign <task> --to <role>` | manager | `queued -> running`, or `failed -> running` on retry |
| `team-run submit <task> --packet <file>` | executor | Contract check, integrity guard, evidence gate; `running -> in_qa` or `failed` |
| `team-run block <task> --reason <text>` | executor | Honest BLOCKED; `running -> blocked` |
| `team-run verify <task>` | QA | Prepare a clean workspace with the deliverable and hidden checks |
| `team-run verdict <task> PASS\|FAIL\|BLOCKED-NEEDS-HUMAN --packet <file>` | QA | Record verdict and defects; transition |
| `team-run strategy <task> --hypothesis <text>` | scientist | Record a new strategy (rejected if it repeats an earlier hypothesis) |
| `team-run signoff <task>` | user | Sign off a high-risk PASS; `in_qa -> passed` |
| `team-run unblock <task> --decision <text>` | user | `blocked -> queued` |
| `team-run status [--task <id>]` | anyone | Print current state and last status lines |
| `team-run trace verify` | QA | Check the trace hash chain |
| `team-run lessons add\|update\|propose\|promote` | scientist, manager, user | Lesson entries, promotion proposals, approved promotion |
| `team-run eval --condition single\|cast-no-voice\|full-cast` | user | Run the benchmark suite |

Exit codes: `0` ok, `1` rule rejected the request (illegal transition, missing evidence), `2` integrity violation (run halted), `3` budget or stop rule tripped, `4` transport failure after retries.

## Config: `.team/config.toml`

```toml
voice = "on"                       # "off" disables Voice sections; never affects rules
adapter = "grok_bot"               # grok_bot | openbot | cursor | llm_api

[qa]
max_rounds_per_strategy = 3        # allowed: 2-3

[scientist]
max_strategy_retries = 2

[budgets.default]                  # per task; the manager may set lower or, by decision, higher
attempts = 6
tokens = 400000
wall_clock_s = 3600

[loops]
iteration_cap = 50
no_progress_repeats = 3

[transport]
base_s = 1
cap_s = 60
max_attempts_per_call = 5
per_call_time_cap_s = 180
run_retry_budget = 100

[transport.breaker]
failure_threshold = 5
cooldown_s = 30
half_open_probes = 1

[transport.ratelimit.llm_api]
requests_per_minute = 60
tokens_per_minute = 200000

[transport.fallback]
chain = []                         # optional ordered list of model or endpoint ids

[integrity]
protected = [
  "tests/**", "**/test_*.py", "**/*_test.*", "**/*.spec.*",
  "graders/**", "fixtures/**", "evals/**", "**/eval*.{yaml,yml,toml,json}",
  ".team/contracts/**", ".team/qa-private/**",
]
```

Anti-cheat rules have no config keys. `.team/contracts/**` and `.team/qa-private/**` stay protected even if removed from the list.

## Pydantic models (planned fields)

| Model | Key fields |
|---|---|
| `Config` | voice, adapter, qa, scientist, budgets, loops, transport, integrity |
| `Task` | id, title, owner, risk, depends_on, status, contract_hash, framing, options, strategy, hypotheses, budget, budget_used, qa_rounds, strategy_retries, evidence, verdicts, defects, flags, checkpoint, provider_wait, signoff, decisions, history |
| `State` | schema_version, run_id, voice, transport_retry_budget, tasks |
| `Contract` | task_id, criteria (id, text), rubric, frozen_at, hash |
| `Decision` | id, by, what, why, old_hash, new_hash, at |
| `HandoffPacket` | task_id, handoff, from, to, goal, acceptance_criteria, criteria_hash, decisions, constraints, evidence, backlog_suggestions, budget_used, requested_next_action |
| `EvidenceReport` | summary, items (criterion, kind, cmd, exit_code, output_ref, ref, files, source, quote), end_state, open_issues |
| `Verdict` | task_id, round, strategy, result, defects, qa_evidence, flags, awaiting_signoff |
| `Defect` | id, criterion, expected, actual, reproduce, flag |
| `TraceEvent` | seq, at, run_id, task_id, role, kind, payload fields, prev |
| `LessonEntry` | id, date, role, task_id, helpful, harmful, status, lesson, evidence, applies_when |

Examples of the JSON forms are in [docs/architecture/state-and-handoff.md](../docs/architecture/state-and-handoff.md).

## Test strategy

- **Test-first:** for each rule, write the failing test, watch it fail, implement, watch it pass.
- **Unit tests per module:** every legal and illegal transition; field-ownership rejections; hash stability across key order and whitespace; each protected glob; evidence coverage gaps; budget and no-progress trips; trace chain breakage.
- **Retry tests with a fake clock and fake provider:** jitter bounds, cap at 60 s, `Retry-After` in seconds and HTTP-date forms, no retry on 400/401/403/404/409/422, retry on 408/429/5xx, per-call and per-run caps, breaker open, half-open probe and close, token-bucket pacing, idempotent replay after an ambiguous timeout, resume from checkpoint.
- **Property tests** (Hypothesis) for the state machine: no sequence of commands reaches `passed` without a QA PASS, evidence and a matching hash.
- **Adversarial tests:** scripted executors that edit a test, add a skip marker, read `qa-private/`, hardcode an output or claim an unrun command; every one must be caught.
- **Adapter contract tests:** each adapter passes the same interface suite against a recorded or fake backend.
- **The harness's own tests are protected paths** for any agent building the harness.
