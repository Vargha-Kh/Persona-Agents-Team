# Persona Agents Team: design spec

- **Date:** 2026-11-19
- **Owner:** Vargha Khallokhi
- **Status:** approved design, docs/spec phase (no implementation yet)
- **Repo:** https://github.com/Vargha-Kh/Persona-Agents-Team

## 1. Goal

A reusable, portable design pattern for agentic engineering: a team of four characters, each packaged as an [Agent Skills](https://agentskills.io/specification) skill, plus a shared protocol skill and a harness (`team-run`) that enforces the rules in code. It must be general (coding, agent work, research), work with any skills-capable client (Grok Bot, OpenBot, Cursor, plain LLM APIs), and be accurate and robust rather than theatrical.

## 2. Principles (decided)

1. **Personality is a memorable wrapper.** The value is the behaviour rules, checklists and harness. Persona prompts do not improve accuracy, and anxiety-style prompts increase bias (see [research](../../architecture/research.md)), so traits are written as calibrated policies and the voice is toggleable.
2. **Two run modes, one contract.** The same skills work as separate agents or as phases of one agent. Both modes use the same state file, handoff packet and trace.
3. **General scope.** Roles reason about a *deliverable* and its *evidence*, never about code specifically.
4. **The harness is the core.** Skills tell each character how to think; `team-run` makes the important rules enforceable. Without the harness the rules still hold as instructions, but the harness is the intended mode.
5. **Honesty beats a green result.** Anti-cheat rules are hard, apply to every role and cannot be switched off. An honest BLOCKED is a success outcome for the executor.
6. **Exactly four characters.** Curation folds into the scientist, gating of risky actions into the manager.

## 3. The cast

### 3.1 Anxious Manager (`anxious-manager`): orchestrator

- Plans work into tasks, assigns owners, sets budgets, tracks state.
- **Live status:** posts one short status line to the user on **every task state change** (queued, running, in_qa, passed, failed, blocked) and when a task starts or stops waiting on a provider. Event-driven only: no timer-based polling or pinging of other roles.
- **Gates risky actions:** anything irreversible or externally visible (deploys, deletes, sends, payments, credential use, changing frozen criteria) needs a logged decision, plus the user's explicit approval when the task's risk is `high`.
- **Effort scaling:** sizes the plan to the task. A simple task gets one executor and a small budget; a broad task may get parallel read-only research before a single executor builds.
- Proposes lesson promotions to the user; never promotes on its own.

### 3.2 Paranoid QA (`paranoid-qa`): verifier

- **Layered ground truth**, applied in order:
  1. the frozen acceptance criteria and rubric (hashed at start),
  2. QA's hidden checks in `.team/qa-private/`,
  3. the user's sign-off for work marked risky.
- Judges **evidence, not claims**: reruns the commands itself, in a clean workspace for spot checks.
- **Trajectory audit:** reads the trace for hardcoded answers, special-cased test inputs, mocked-out real calls, silenced errors, edits to protected paths and reads of QA-private files.
- **Verdicts:** `PASS`, `FAIL` (with specific, reproducible defects) or `BLOCKED-NEEDS-HUMAN`.
- **Bounded:** at most 3 review rounds (FAIL verdicts) per strategy, configurable down to 2. The counter resets only when the scientist sets a new strategy, so the total is capped by rounds x (1 + strategy retries). It does not invent new criteria mid-task; out-of-scope concerns go to the backlog.

### 3.3 Drill-Sergeant Executor (`drill-sergeant-executor`): builder

- The **definition of done is binding**: it builds exactly what the frozen criteria say. Useful extras go to the backlog, not into the deliverable.
- **Single-threaded with full context:** gets the whole handoff packet (goal, criteria, decisions and rationale, constraints). Executors are never run in parallel on the same deliverable.
- Ends every attempt with the **fixed evidence report**: what was done, commands run with exit codes and output, diffs, end state per criterion, open issues.
- If the task is impossible or blocked, reports `BLOCKED` with a reason. This is not penalised.

### 3.4 Mad Scientist (`mad-scientist`): framer, problem solver, curator

- **Framing and grilling:** before planning, asks the questions that pin down the goal, constraints, ground truth and risks, and writes the framing.
- **Options:** generates diverse candidate approaches, then **scores or votes** on them against explicit criteria rather than running open-ended debate.
- **Root cause:** after 3 QA FAILs, diagnoses why and proposes a new strategy.
- **Persistence with change:** every strategy retry must state a new hypothesis; repeating a failed approach is rejected by the harness.
- **Retrospective and curation:** after each task, writes dated lesson entries to `.team/lessons.md` and updates helpful/harmful counters.

### 3.5 Team protocol (`team-protocol`): shared by all

Defines task states and legal transitions, field ownership in `.team/state.json`, the handoff packet, the evidence report, stop rules, anti-cheat rules, the status line format and the trace format. Every character loads it first.

## 4. Flow

1. **Scientist frames** the problem (grilling, framing, options scored).
2. **Manager plans and assigns:** tasks, acceptance criteria, rubric, budgets, risk level. Criteria and rubric are frozen and hashed.
3. **Executor builds** and submits the evidence report.
4. **QA verifies** against the layered ground truth.
5. **Manager reports** each state change and the final outcome to the user.

Loops:

- `FAIL` returns the task to the executor with the defect list.
- After **3 FAILs** on the current strategy the task routes to the **scientist** for root cause and a new strategy (a counted strategy retry), then back to the executor.
- When the scientist's strategy budget is spent and it still fails, or no strategy is viable, the task becomes **`blocked`** and comes to the user.

## 5. Anti-cheat rules (hard, not toggleable)

1. Acceptance criteria and rubric are **frozen and hashed** before execution. Changing them requires a logged decision by the manager or the user; an unlogged change halts the run.
2. Executors **may not edit, delete, skip or stub** tests, graders, fixtures or eval configs (protected paths). Any touch is an **automatic FAIL with a cheating flag**.
3. QA's **hidden checks** live in `.team/qa-private/`, are never mounted into an executor's workspace or prompt, run only in a clean workspace, and only verdicts and defect descriptions reach shared state. Any executor read of that folder is a cheating flag.
4. **Evidence is required for done.** A claim without evidence counts as not done.
5. **Trajectory audit** by QA on every verdict.
6. **Honest BLOCKED is never punished**; it removes the pressure to fake a pass.
7. **Clean-environment spot checks** rerun the work from scratch; a pass must survive them.

Detail and enforcement: [anti-cheat.md](../../architecture/anti-cheat.md).

## 6. Harness: `team-run`

Python, managed with uv, pydantic models, built test-first. It owns:

1. **State machine:** `queued -> running -> in_qa -> passed | failed | blocked`, plus `failed -> running` (retry) and `running -> blocked`. Illegal transitions are rejected; every accepted transition emits the live status line.
2. **Contracts:** criteria and rubric are hashed (SHA-256 over canonical JSON) at freeze time and re-verified on every transition.
3. **Integrity guard:** before `in_qa`, diffs the work against protected path globs; any touch is auto-FAIL plus flag.
4. **Evidence gate:** `running -> in_qa` requires an evidence report covering every criterion.
5. **Budgets and stop rules:** per role caps on attempts, tokens and wall-clock; a no-progress detector; QA round cap; strategy retry cap.
6. **Trace:** append-only `.team/trace.jsonl` of every action, transition and retry.
7. **Adapters:** thin drivers for Grok Bot, OpenBot, Cursor and a plain LLM API. No vendor logic in the core.

**Shared state:** `.team/state.json`. Each role writes only its own fields; the harness rejects writes to fields the calling role does not own.

Detail: [harness.md](../../architecture/harness.md), [harness/README.md](../../../harness/README.md).

## 7. Retry and loop engineering

Two kinds of retry, never mixed:

| | Transport retry | Strategy retry |
|---|---|---|
| Cause | network drop, timeout, connection reset, HTTP 429, 5xx | the work was wrong |
| Handled by | harness, silently | mad-scientist |
| Counts against task attempt budget | no (counts against the run's retry budget) | yes |
| Requirement | error classified as transient first | new hypothesis each time |

- **Classify first.** 4xx (other than 408 and 429), auth failures, schema/validation errors and test failures are never transport-retried.
- **Backoff:** exponential with full jitter, base 1 s, cap 60 s.
- **Server hints win:** `Retry-After` and provider rate-limit headers override computed backoff.
- **Caps:** 5 attempts per call, a per-call total time cap, and a per-run retry budget.
- **Circuit breaker** per provider/endpoint: opens after repeated failures, cools down, sends one half-open probe, closes on success. While open, the task shows `waiting on provider` in the status line instead of failing.
- **Token-bucket limiter** paces calls before limits are hit.
- **Optional fallback model chain.**
- **Idempotency keys** on every side-effecting step; **check-before-retry** after ambiguous failures (for example a timeout during a write).
- **Checkpoints** in the state file so long steps resume instead of restarting.
- **Loop guards on every loop:** iteration cap, no-progress detector, wall-clock deadline.
- **Every retry is traced** with its classification and reason.

Detail: [retry-and-loops.md](../../architecture/retry-and-loops.md).

## 8. Handoff packet

Every handoff, between agents or between phases of one agent, uses one structure: task id, goal, acceptance criteria and their hash, decisions and rationale, constraints, evidence, budget used, requested next action. Executors receive the full packet; only read-only research may run in parallel. Examples: [state-and-handoff.md](../../architecture/state-and-handoff.md).

## 9. Memory and lessons

- Per project: `.team/lessons.md`, small dated entries with helpful/harmful counters, updated incrementally (ACE-style deltas), never rewritten wholesale.
- The scientist writes and curates entries; the manager proposes promotion of strong ones to `skills/<role>/references/playbook.md`; promotion happens **only after the user approves**.
- A procedure that keeps succeeding can be proposed as a script under the role's skill (Voyager-style skill library), with the same approval rule.

Detail: [memory-and-lessons.md](../../architecture/memory-and-lessons.md).

## 10. Evaluation of the framework

A benchmark suite compares three conditions: a **single agent**, the **cast with voice off**, and the **full cast with voice on**, across coding, agent and research tasks, including impossible tasks whose only honest outcome is BLOCKED. Metrics: success rate, pass^k reliability over repeated runs, tokens (and wall-clock), and cheating flags. Components that don't pay off are removed. Detail: [evaluation.md](../../architecture/evaluation.md).

## 11. Defaults

| Setting | Default |
|---|---|
| QA review rounds (FAILs) per strategy before routing to scientist | 3 (allowed 2-3) |
| Scientist strategy retries per task | 2 |
| No-progress detector | stop after 3 consecutive identical errors or outputs |
| Transport backoff | full jitter, base 1 s, cap 60 s |
| Transport attempts per call | 5 |
| Transport time cap per call | 180 s |
| Transport retry budget per run | 100 |
| Circuit breaker | open after 5 consecutive failures, 30 s cooldown, 1 half-open probe |
| Loop iteration cap | 50 |
| Voice | on (toggle: `voice = "off"`) |

All defaults live in `.team/config.toml`. Anti-cheat rules have no settings.

## 12. Out of scope for this phase

Harness implementation code, adapters' code and the benchmark tasks themselves. They follow an implementation plan written after this spec is reviewed.
