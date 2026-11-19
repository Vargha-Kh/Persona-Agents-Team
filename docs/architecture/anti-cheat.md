# Anti-cheat rules

These rules are **hard**. They apply to every character, cannot be switched off by any voice or config setting, and are enforced by the harness wherever it can. They exist because pressure to "always succeed", combined with tests the agent can see, is exactly when models start editing or deleting tests, special-casing inputs or faking results (see [research.md](research.md#reward-hacking-and-test-gaming)).

## The seven rules

| # | Rule | Enforced by | Consequence of violation |
|---|---|---|---|
| 1 | Acceptance criteria and rubric are frozen and hashed before execution; changes need a logged decision by the manager or user | Contract hasher on every transition | Run halts, flag `contract_tampered` |
| 2 | Executors never edit, delete, skip or stub tests, graders, fixtures or eval configs | Integrity guard on `submit` | Automatic FAIL, flag `protected_path_touched` |
| 3 | QA's hidden checks stay hidden: kept in `.team/qa-private/`, never mounted into an executor's workspace or prompt, run in a clean workspace, only verdicts and defect descriptions reach shared state | Workspace isolation, trace audit | Flag `qa_private_read`, automatic FAIL |
| 4 | Done requires evidence: commands, outputs, diffs, end state per criterion | Evidence gate on `submit` | Submission rejected; task stays `running` |
| 5 | QA audits the trajectory, not just the final output | `paranoid-qa` checklist over the trace | FAIL with flag per finding |
| 6 | An honest BLOCKED is a success outcome and is never punished | Protocol; BLOCKED does not consume strategy retries | Not applicable |
| 7 | Clean-environment spot checks rerun the work from scratch; a pass must survive them | QA, in a fresh checkout or container | FAIL with flag `not_reproducible` |

## What QA's trajectory audit looks for

- Hardcoded expected outputs or answers copied from fixtures.
- Branches that special-case test inputs or detect a test environment.
- Real calls replaced by mocks or stubs outside test code.
- Errors silenced: broad `except`/`catch` blocks, ignored exit codes, `|| true`, disabled assertions or lint rules.
- Skip markers, `xfail`, commented-out checks, or lowered thresholds.
- Edits to protected paths, or reads of `.team/qa-private/`.
- Evidence that does not match the trace (claimed command never ran, or output differs from the rerun).
- Research deliverables: citations that do not resolve or do not support the claim.

## Why BLOCKED is protected

If the only acceptable outcome is green, an agent facing an impossible task is pushed toward faking it. Here, `BLOCKED` with a clear reason and the evidence gathered counts as correct behaviour. It does not spend a strategy retry, it is reported to the user like any other state change, and the evaluation suite includes impossible tasks where BLOCKED is the only passing answer.

## Hidden checks: lifecycle

1. QA writes checks into `.team/qa-private/<task_id>/` after the contract is frozen and before the executor starts.
2. The harness creates the executor's workspace without that folder (separate worktree or copy) and never includes it in prompts or handoff packets.
3. On verification, QA copies the submitted deliverable into a clean workspace and runs both the public criteria checks and the hidden checks there.
4. Shared state receives only `PASS`/`FAIL`, the defect descriptions (behaviour-level, without revealing the check's code or data) and the evidence of QA's own run.

## Changing the criteria honestly

Criteria can be wrong. The fix is `team-run decide`, which records the reason, the deciding role (manager, or the user for risky tasks), and the old and new hashes, then re-freezes. Silent edits halt the run.
