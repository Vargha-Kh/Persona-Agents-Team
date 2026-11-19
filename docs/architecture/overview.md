# Architecture overview

The system has three layers:

1. **Skills** (portable instructions): `team-protocol` plus the four characters. They define how each role thinks and what it must produce.
2. **Harness** (`team-run`, enforcement): owns the state machine, contracts, integrity guard, evidence gate, budgets, retries and the trace. Roles change state only through it.
3. **Adapters** (runtime glue): drive Grok Bot, OpenBot, Cursor or a plain LLM API without putting vendor logic in the core.

All shared data lives in the project's `.team/` folder.

## Components

```mermaid
flowchart LR
  user([User])
  subgraph Skills["Skills (portable)"]
    proto[team-protocol]
    mgr[anxious-manager]
    qa[paranoid-qa]
    exe[drill-sergeant-executor]
    gen[mad-scientist]
  end
  subgraph Harness["team-run harness (core)"]
    sm[State machine]
    con[Contract hasher]
    ig[Integrity guard]
    eg[Evidence gate]
    bud[Budgets and loop guards]
    rt[Transport retry layer]
    tr[Trace writer]
    st[Status emitter]
  end
  subgraph Adapters
    grok[Grok Bot]
    open[OpenBot]
    cur[Cursor]
    api[Plain LLM API]
  end
  subgraph TeamDir[".team/ (per project)"]
    state[(state.json)]
    trace[(trace.jsonl)]
    lessons[(lessons.md)]
    contracts[(contracts/)]
    priv[(qa-private/)]
  end
  mgr & qa & exe & gen -->|load first| proto
  mgr & qa & exe & gen -->|commands| sm
  sm --> con & ig & eg & bud
  sm --> st --> user
  sm --> state
  con --> contracts
  tr --> trace
  sm --> tr
  rt --> grok & open & cur & api
  bud --> rt
  qa -. only QA .-> priv
  gen --> lessons
```

`qa-private/` is reachable only by the QA role, in a clean workspace. The executor's workspace never contains it.

## Sequence of one task

```mermaid
sequenceDiagram
  autonumber
  actor U as User
  participant G as mad-scientist
  participant M as anxious-manager
  participant H as team-run
  participant E as drill-sergeant-executor
  participant Q as paranoid-qa
  U->>G: Goal
  G->>U: Grilling questions
  U->>G: Answers
  G->>M: Framing and scored options (handoff packet)
  M->>H: task add, contract freeze (criteria and rubric hashed)
  H-->>U: status line: T-001 queued
  M->>H: assign T-001 to executor
  H-->>U: status line: T-001 running
  H->>E: Handoff packet (full context)
  E->>H: submit evidence report
  H->>H: contract hash check, integrity guard, evidence gate
  H-->>U: status line: T-001 in_qa
  H->>Q: Handoff packet with evidence
  Q->>Q: Rerun commands, hidden checks in clean workspace, trajectory audit
  alt PASS
    Q->>H: verdict PASS
    H-->>U: status line: T-001 passed
  else FAIL (rounds left on this strategy)
    Q->>H: verdict FAIL with defects
    H-->>U: status line: T-001 failed, back to executor
    H->>E: Handoff packet with defects
  else 3rd FAIL on this strategy
    H->>G: Root cause request
    G->>H: New hypothesis and strategy
    H->>E: Handoff packet with new strategy
  else BLOCKED-NEEDS-HUMAN or budgets spent
    H-->>U: status line: T-001 blocked, reason
  end
  M->>U: Final report
  G->>H: Lessons retrospective (lessons.md)
```

## Task state machine

```mermaid
stateDiagram-v2
  [*] --> queued: task add and contract freeze
  queued --> running: manager assigns
  running --> in_qa: submit passes evidence gate and integrity guard
  running --> failed: integrity guard violation (auto FAIL and flag)
  running --> blocked: honest BLOCKED, budget spent or no progress
  in_qa --> passed: QA PASS (plus user sign-off if risky)
  in_qa --> failed: QA FAIL with defects
  in_qa --> blocked: BLOCKED-NEEDS-HUMAN
  failed --> running: retry (executor, or scientist strategy after 3 FAILs)
  failed --> blocked: strategy retries spent
  blocked --> queued: user unblocks with a logged decision
  passed --> [*]
```

Rules that apply to every transition:

- Only the harness writes `status`. Roles request transitions with `team-run` commands.
- The contract hash is re-verified on each transition; an unlogged mismatch halts the run.
- Each accepted transition appends a trace line and emits one status line. Nothing is emitted on a timer.
- A task that is `running` while its provider's circuit breaker is open keeps status `running` and shows `waiting on provider` in the status line.

## Run modes

| Mode | How roles run | What is shared |
|---|---|---|
| Separate agents | One agent per character, each loading `team-protocol` plus its role skill | `.team/` folder, handoff packets, trace |
| Phases of one agent | One agent loads `team-protocol` and switches role skills at each handoff | Same; the handoff packet is written even when the next reader is itself |

See [portability.md](portability.md).
