# Retry and loop engineering

Two kinds of retry exist, and they must never be mixed up: **transport retries** recover from an unreliable connection, **strategy retries** recover from wrong work. Mixing them either hides real failures behind "just retry" or burns the task's budget on network noise.

## Transport vs strategy retries

| | Transport retry | Strategy retry |
|---|---|---|
| Trigger | Network drop, DNS failure, timeout, connection reset, HTTP 408, 429, 5xx, mid-stream disconnect | 3 QA FAILs on the current strategy |
| Owner | Harness retry layer | mad-scientist |
| Visible to roles | No (only through `waiting on provider` and the trace) | Yes |
| Counts against | The run's transport retry budget | The task's strategy retry budget |
| Rule | Same request, same idempotency key | Must state a new hypothesis, different from every previous one |

## Classify first

Every error is classified before anything is retried:

| Class | Examples | Action |
|---|---|---|
| `transient` | connection reset, timeout before send, 408, 429, 500, 502, 503, 504, stream cut | Transport retry |
| `ambiguous` | timeout or disconnect after a side-effecting request was sent | Check-before-retry, then retry only if the effect did not happen |
| `permanent` | 400, 401, 403, 404, 409, 422, auth failure, schema or validation error | No retry; surface to the role |
| `task_failure` | failing test, QA FAIL, wrong output | Never a transport retry; goes through the task loop |

Retrying a permanent error or a task failure at transport level is forbidden, because it only hides the real problem.

## The safe transport loop

```
attempt = 0; start = now()
loop:
  wait for token bucket (provider)
  if breaker(provider) is open: mark "waiting on provider"; wait for half-open; continue
  response = call(request, idempotency_key)
  if success: breaker.record_success(); return
  cls = classify(response or error)
  if cls in (permanent, task_failure): return error
  if cls == ambiguous and probe(step) shows effect applied: return recovered result
  attempt += 1; run.retry_budget -= 1; breaker.record_failure()
  trace(retry, cls, reason, attempt, delay)
  if attempt >= 5 or now() - start > per_call_cap or run.retry_budget <= 0: return error
  delay = server_hint(response) or random(0, min(60, 1 * 2**attempt))
  sleep(delay)
```

- **Backoff:** exponential with full jitter, `delay = random(0, min(cap, base * 2^attempt))`, base 1 s, cap 60 s. Jitter keeps parallel agents from retrying in lockstep.
- **Server hints win:** `Retry-After` (seconds or HTTP date) and provider rate-limit reset headers override the computed delay, still bounded by the per-call time cap.
- **Caps:** 5 attempts per call; 180 s total per call; 100 transport retries per run. Exceeding any cap returns the error to the role as a real failure.

## Circuit breaker (per provider or endpoint)

- **Closed:** calls flow; consecutive failures are counted.
- **Open:** after 5 consecutive transient failures, calls stop for a 30 s cooldown. Tasks waiting on it stay `running` and the status line shows `waiting on provider`.
- **Half-open:** after cooldown, exactly one probe call is allowed. Success closes the breaker; failure reopens it with a fresh cooldown.
- Breaker open and close events are traced and emit a status line.

## Rate limiting

A token bucket per provider (requests per minute and, where known, tokens per minute) paces calls before the provider limit is hit. Buckets are refilled from config and corrected by rate-limit headers when present.

## Fallback chain (optional)

A configured ordered list of models or endpoints. The harness moves to the next entry only when the current one's breaker is open or its per-call caps are spent on transient errors. Fallbacks are traced, and QA sees which model produced each step.

## Making retries safe to repeat

- **Idempotency keys:** every side-effecting step gets `key = sha256(run_id, task_id, step_id)`, stable across retries, passed to providers that support it and recorded in the trace.
- **Check-before-retry:** after an ambiguous failure, the adapter's `probe(step)` checks whether the effect already happened (file written, message sent, record created). Only if it did not does the retry go ahead.
- **Checkpoints:** long steps write progress to the task's `checkpoint` field (step id, completed sub-steps, artifacts). After a dropped connection the step resumes from the last checkpoint.

## Loop guards on every loop

Every loop in the system, including transport loops, the QA/executor loop, the scientist strategy loop and agent tool loops, has all three:

1. **Iteration cap** (default 50 for agent tool loops; the specific caps above for retries and rounds).
2. **No-progress detector:** stop after 3 consecutive identical errors or outputs (compared by hash).
3. **Wall-clock deadline** from the role's budget.

Whichever trips first stops the loop with a traced reason; a stopped task loop moves the task to `blocked`.

## Tracing

Every retry writes a trace line with `kind: "retry"`, the error class, the reason, the attempt number, the delay used and its source (`jitter`, `retry_after` or `ratelimit_header`). This lets QA tell a flaky network from a hidden failure. Example in [state-and-handoff.md](state-and-handoff.md#trace-line).
