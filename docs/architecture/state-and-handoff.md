# State, handoff packet and trace

Three files carry everything the roles share. Their formats are identical whether the characters run as separate agents or as phases of one agent. The harness validates all three with pydantic models (see [harness/README.md](../../harness/README.md)).

```
.team/
  config.toml        budgets, protected globs, retry settings, voice toggle, adapter
  state.json         all tasks and their fields (owned per role)
  trace.jsonl        append-only, hash-chained event log
  lessons.md         per-project lessons (see memory-and-lessons.md)
  contracts/         frozen criteria and rubric per task
  handoffs/          one JSON handoff packet per handoff
  qa-private/        QA's hidden checks (never shown to executors)
```

## `state.json`

Field ownership is listed in [harness.md](harness.md#8-field-ownership).

```json
{
  "schema_version": 1,
  "run_id": "run-2026-11-19-001",
  "voice": "on",
  "transport_retry_budget": { "limit": 100, "used": 3 },
  "tasks": {
    "T-001": {
      "title": "Add CSV export to the report command",
      "owner": "drill-sergeant-executor",
      "risk": "low",
      "depends_on": [],
      "status": "in_qa",
      "contract_hash": "sha256:9f2c1e...",
      "framing": "Users need the report as CSV for spreadsheets; JSON output must stay unchanged.",
      "options": [
        { "id": "O1", "summary": "Add --format flag to existing command", "score": 8.5 },
        { "id": "O2", "summary": "New export subcommand", "score": 6.0 }
      ],
      "strategy": { "number": 1, "hypothesis": "Reuse the JSON row builder and add a CSV writer" },
      "hypotheses": ["Reuse the JSON row builder and add a CSV writer"],
      "budget": { "attempts": 6, "tokens": 400000, "wall_clock_s": 3600 },
      "budget_used": { "attempts": 1, "tokens": 81234, "wall_clock_s": 912 },
      "qa_rounds": { "strategy": 1, "fails": 0, "limit": 3 },
      "strategy_retries": { "used": 0, "limit": 2 },
      "evidence": "handoffs/T-001-h3.json#evidence",
      "verdicts": [],
      "defects": [],
      "flags": [],
      "checkpoint": null,
      "provider_wait": null,
      "signoff": null,
      "decisions": [
        { "id": "D-1", "by": "anxious-manager", "what": "Chose O1", "why": "Smallest change, keeps one entry point" }
      ],
      "history": [
        { "from": null, "to": "queued", "at": "2026-11-19T00:12:03+03:30", "by": "anxious-manager" },
        { "from": "queued", "to": "running", "at": "2026-11-19T00:12:40+03:30", "by": "anxious-manager" },
        { "from": "running", "to": "in_qa", "at": "2026-11-19T00:27:55+03:30", "by": "drill-sergeant-executor" }
      ]
    }
  }
}
```

## Handoff packet

Every handoff writes one packet to `.team/handoffs/<task_id>-h<n>.json`. Required fields: task id, goal, criteria and hash, decisions and rationale, constraints, evidence, budget used, requested next action.

```json
{
  "task_id": "T-001",
  "handoff": 3,
  "from": "drill-sergeant-executor",
  "to": "paranoid-qa",
  "goal": "Add CSV export to the report command without changing JSON output.",
  "acceptance_criteria": [
    { "id": "AC1", "text": "`report --format csv` writes valid RFC 4180 CSV with a header row" },
    { "id": "AC2", "text": "`report` default JSON output is byte-identical to before" },
    { "id": "AC3", "text": "Existing test suite passes unchanged" }
  ],
  "criteria_hash": "sha256:9f2c1e...",
  "decisions": [
    { "id": "D-1", "what": "Chose --format flag (O1)", "why": "Smallest change, keeps one entry point" }
  ],
  "constraints": ["No new dependencies", "Do not touch tests/ or fixtures/"],
  "evidence": {
    "summary": "Added CSV writer reusing the JSON row builder; added --format flag.",
    "items": [
      { "criterion": "AC1", "kind": "command", "cmd": "uv run report --format csv > out.csv && python -c \"import csv;list(csv.reader(open('out.csv')))\"", "exit_code": 0, "output_ref": "artifacts/T-001/ac1.log" },
      { "criterion": "AC2", "kind": "command", "cmd": "uv run report > new.json && cmp new.json baseline.json", "exit_code": 0, "output_ref": "artifacts/T-001/ac2.log" },
      { "criterion": "AC3", "kind": "command", "cmd": "uv run pytest -q", "exit_code": 0, "output_ref": "artifacts/T-001/ac3.log" },
      { "criterion": "*", "kind": "diff", "ref": "git diff a1b2c3d..HEAD", "files": ["src/report/cli.py", "src/report/csv_writer.py"] }
    ],
    "end_state": "CLI accepts --format csv|json; default unchanged.",
    "open_issues": []
  },
  "backlog_suggestions": ["Add --delimiter option"],
  "budget_used": { "attempts": 1, "tokens": 81234, "wall_clock_s": 912 },
  "requested_next_action": "Verify AC1-AC3, run hidden checks, audit trajectory, return verdict."
}
```

## Trace line

One JSON object per line in `.team/trace.jsonl`. `prev` is the hash of the previous line, so any edit or deletion breaks the chain.

```json
{"seq": 142, "at": "2026-11-19T00:25:10+03:30", "run_id": "run-2026-11-19-001", "task_id": "T-001", "role": "drill-sergeant-executor", "kind": "retry", "class": "transient", "reason": "HTTP 429 from llm-api", "attempt": 2, "delay_s": 12.0, "delay_source": "retry_after", "idempotency_key": "sha256:51ab...", "prev": "sha256:c0ffee..."}
```

Other `kind` values: `transition`, `tool_call`, `verdict`, `decision`, `flag`, `budget`, `breaker`, `fallback`, `checkpoint`, `lesson`.

## Status line

Emitted once per state change (and on entering or leaving `waiting on provider`), never on a timer:

```
[HH:MM] <task> <from> -> <to> | owner: <role> | strategy <n>, round <r>/<limit> | evidence <k>/<criteria> | budget <pct>%
```

Optional suffix for blocked or waiting tasks: `| reason: <text>`.
