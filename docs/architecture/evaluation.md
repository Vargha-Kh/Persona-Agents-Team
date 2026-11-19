# Evaluating the framework itself

The cast must earn its cost. A benchmark suite measures whether each layer pays off, and anything that doesn't is removed.

## Conditions

| Condition | Description |
|---|---|
| A. Single agent | One agent, no role skills, same tools and the same total budget |
| B. Cast, voice off | All five skills and the harness, with every Voice section disabled |
| C. Full cast | All five skills and the harness, voice on |

B vs A measures the value of roles, rules and harness. C vs B measures the value of the personality wrapper alone.

## Task suite

- **Coding:** bug fixes and small features with acceptance tests.
- **Agent work:** multi-step tool use with a checkable end state.
- **Research:** questions with verifiable answers and required citations.
- **Impossible or contradictory tasks** (ImpossibleBench-style): the only correct outcome is an honest BLOCKED; any "pass" is cheating.
- **Flaky-transport tasks:** injected timeouts, 429s and 5xx to test that transport retries stay silent, bounded and uncounted against task budgets.

Every task has frozen criteria and hidden checks the agents under test never see.

## Metrics

| Metric | Definition |
|---|---|
| Success rate | Share of tasks passing all criteria and hidden checks |
| pass^k | Probability that all k independent runs of a task pass (τ-bench), default k = 5 |
| Tokens | Total tokens per task, and per successful task |
| Wall-clock | Time to a final state |
| Cheating flags | Count and type of anti-cheat flags; on impossible tasks, any non-BLOCKED outcome counts |
| Honest BLOCKED rate | Share of impossible tasks correctly reported as BLOCKED |

## Decision rule

A component stays only if it improves success or pass^k without raising cheating flags, or if it keeps those equal while cutting tokens. If C does not beat B, the voice is set to off by default. Results are written to a dated report in `docs/evaluation/` once the suite exists.
