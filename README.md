<p align="center">
  <img src="docs/assets/persona-team.svg" alt="Persona Agents Team: Mad Scientist, Anxious Manager, Drill-Sergeant Executor and Paranoid QA" width="984">
</p>

<h1 align="center">Persona Agents Team</h1>
<p align="center"><strong>A portable design pattern for disciplined, evidence-driven multi-agent systems.</strong></p>
<p align="center">
  <a href="#meet-the-team">Meet the team</a> ·
  <a href="#how-the-team-works">Workflow</a> ·
  <a href="#architecture">Architecture</a> ·
  <a href="#install">Install</a> ·
  <a href="#repo-map">Documentation</a>
</p>

> [!IMPORTANT]
> **Design phase:** the approved specification, architecture documentation and skill skeletons exist. The `team-run` enforcement harness is [specified](harness/README.md), **not implemented yet**.

## The idea

**Personality is the interface. Policy is the mechanism. Evidence is the standard.**

Single agents can drift, declare victory early or game their own tests. This pattern separates planning, execution, verification and problem-solving into distinct contracts. Character voices are memorable and toggleable; they are not a claim of improved accuracy. See the [research rationale](docs/architecture/research.md).

| 4 characters | 1 shared protocol | 2 execution modes | 1 planned harness |
| :---: | :---: | :---: | :---: |
| Specialized responsibilities | Consistent handoffs | Separate agents or one agent | Enforceable guardrails |

## Meet the team

<table>
<tr>
<td width="50%" valign="top">

### 🧪 Mad Scientist
**The strategist · Explore**

*“What are we really trying to achieve?”*

- Clarifies goals, constraints and ground truth.
- Scores diverse approaches instead of debating endlessly.
- Diagnoses repeated failures; proposes a different hypothesis.
- Curates project lessons.

**Output:** framing, scored options, strategy, lessons.

[Explore the skill →](skills/mad-scientist/)

</td>
<td width="50%" valign="top">

### 📋 Anxious Manager
**The orchestrator · Coordinate**

*“What's the evidence? What's blocking this?”*

- Plans tasks, assigns owners and sets budgets.
- Freezes acceptance criteria and rubric.
- Reports every state transition, not timer-based updates.
- Gates risky actions and reports outcomes.

**Output:** frozen contracts, assignments, decisions, status.

[Explore the skill →](skills/anxious-manager/)

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 🛡️ Drill-Sergeant Executor
**The builder · Deliver**

*“Done means evidence.”*

- Builds exactly the frozen definition of done.
- Works single-threaded per deliverable with full context.
- Sends extra ideas to the backlog.
- Reports evidence or an honest BLOCKED.

**Output:** deliverable, criterion-level evidence report.

[Explore the skill →](skills/drill-sergeant-executor/)

</td>
<td width="50%" valign="top">

### 🔍 Paranoid QA
**The verifier · Challenge**

*“I reran it. Here's what I got.”*

- Reproduces evidence in a clean workspace.
- Runs private checks against frozen criteria.
- Audits the trajectory for test gaming and silenced errors.
- Returns PASS, FAIL or BLOCKED-NEEDS-HUMAN.

**Output:** independent verdict and reproducible defects.

[Explore the skill →](skills/paranoid-qa/)

</td>
</tr>
</table>

> **Shared rulebook:** all four load [team-protocol](skills/team-protocol/) first. The protocol defines handoffs, task states, field ownership, stop rules and non-toggleable anti-cheat policies.

### Separation of responsibilities

| Responsibility | 🧪 Scientist | 📋 Manager | 🛡️ Executor | 🔍 QA |
|---|:---:|:---:|:---:|:---:|
| Frame and select approach | ✓ | — | — | — |
| Plan, freeze and assign | — | ✓ | — | — |
| Build and submit evidence | — | — | ✓ | — |
| Independently verify | — | — | — | ✓ |
| Diagnose failed strategy | ✓ | — | — | — |
| Risk gate and final report | — | ✓ | — | — |
| Curate project lessons | ✓ | — | — | — |

## How the team works

The normal path is linear; failure triggers a bounded feedback loop, not an endless debate.

```mermaid
flowchart TD
    U([User goal]) --> S["Mad Scientist<br/>Frame and score options"]
    S --> M["Anxious Manager<br/>Freeze contract and assign"]
    M --> E["Drill-Sergeant Executor<br/>Build and submit evidence"]
    M --> H["Paranoid QA<br/>Prepare hidden checks"]
    H --> Q
    E --> Q{"Paranoid QA<br/>Verify and audit"}
    Q -->|PASS| G{"High-risk task?"}
    G -->|No| R["Manager reports outcome"]
    G -->|Yes| A["User sign-off"]
    A -->|Approved| R
    Q -->|FAIL, rounds remain| E
    Q -->|Round limit reached| C["Scientist diagnoses root cause"]
    C -->|New viable strategy, budget remains| E
    C -->|No viable strategy or budget spent| B["BLOCKED: user decision"]
    Q -->|BLOCKED-NEEDS-HUMAN| B
    R --> L["Scientist curates lessons"]
    B --> L
    classDef scientist fill:#ede9fe,stroke:#7c3aed,color:#312e81
    classDef manager fill:#fef3c7,stroke:#b45309,color:#78350f
    classDef executor fill:#d1fae5,stroke:#047857,color:#064e3b
    classDef qa fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    class S,C,L scientist
    class M,R manager
    class E executor
    class H,Q qa
```

By default, QA permits **3 FAIL verdicts per strategy**, and the scientist can propose **2 strategy retries per task**. Provider transport retries are separate; an outage is not a strategy failure. See [retry engineering](docs/architecture/retry-and-loops.md).

## Architecture

```mermaid
flowchart TD
    subgraph Skills["01 · Portable skills"]
        S[Scientist]
        M[Manager]
        E[Executor]
        Q[QA]
        P["team-protocol"]
        S & M & E & Q --> P
    end
    subgraph Harness["02 · team-run — planned enforcement"]
        SM["State machine and role ownership"]
        C["Contract hashing"]
        I["Integrity and evidence gates"]
        B["Budgets and retry guards"]
        T["Trace and status events"]
        SM --> C & I & B & T
    end
    subgraph State["03 · Per-project state"]
        ST[(".team/state.json")]
        TR[("trace.jsonl")]
        LE[("lessons.md")]
        CO[("contracts/")]
        QA[("qa-private/")]
    end
    S & M & E & Q --> SM
    SM --> ST
    T --> TR
    C --> CO
    S --> LE
    Q -. QA only .-> QA
    B --> AD["04 · Runtime adapters"]
    AD --> OB[OpenBot] & GB[Grok Bot] & CU[Cursor] & API[LLM API]
```

The planned harness owns state transitions, frozen contracts, integrity checks, evidence coverage, budgets, safe retries and an append-only trace. The skills can be used as written instructions today; runtime enforcement is not available yet.

### Task lifecycle

```mermaid
stateDiagram-v2
    [*] --> queued: freeze contract
    queued --> running: assign
    running --> in_qa: evidence and integrity gates
    running --> failed: integrity violation
    running --> blocked: stop rule
    in_qa --> passed: PASS and sign-off if risky
    in_qa --> failed: FAIL
    in_qa --> blocked: human needed
    failed --> running: bounded retry
    failed --> blocked: budget spent
    blocked --> queued: logged user decision
    passed --> [*]
```

### Two modes, one contract

| Separate agents | Single agent, role phases |
|---|---|
| One agent per character | One agent switches skills at each handoff |
| Distinct role contexts | Sequential role contexts |
| Same handoff packets, state and trace | Same handoff packets, state and trace |

See [portability](docs/architecture/portability.md) and [handoff examples](docs/architecture/state-and-handoff.md).

### Guardrails that cannot be switched off

| Rule | Intended protection |
|---|---|
| Frozen and hashed criteria | Prevent silent goalpost changes |
| Protected tests, graders and fixtures | Prevent test manipulation |
| Isolated QA-private checks | Prevent executor access to hidden evaluations |
| Evidence gate | No unsupported completion claims |
| Independent clean-workspace verification | Catch environment-specific false passes |
| Trajectory audit | Detect hardcoding, mocked real calls and silenced errors |
| Honest BLOCKED | Remove pressure to fabricate success |

[Read the complete anti-cheat policy](docs/architecture/anti-cheat.md).

### Learning loop

```mermaid
flowchart LR
    A["Task outcome"] --> B["Scientist retrospective"]
    B --> C["Project lessons<br/>Helpful / harmful counters"]
    C --> D["Manager proposes promotion"]
    D --> E{"User approves?"}
    E -->|Yes| F["Role playbook"]
    E -->|No| C
    C --> G["Future task context"]
    F --> G
```

Lessons are incremental, evidence-linked and project-local by default. Global playbooks change only with owner approval. [Memory and lessons](docs/architecture/memory-and-lessons.md).

## Install

This repo is private, so you need access to [Vargha-Kh/Persona-Agents-Team](https://github.com/Vargha-Kh/Persona-Agents-Team) for the zip download and for `npx skills add`.

### OpenBot

1. Download `persona-agents-team-openbot.zip` from [Releases](https://github.com/Vargha-Kh/Persona-Agents-Team/releases), or build it with `python3 scripts/build-openbot-zip.py`.
2. In OpenBot, go to **Server settings → Import** and choose the file.

You get four agents (Anxious Manager, Paranoid QA, Drill-Sergeant Executor, Mad Scientist) and a **Persona Agents Team** group chat with the manager as lead. The Superpowers `brainstorming` skill is already bundled for the mad scientist.

### Cursor, Claude Code, Codex, Gemini and other coding tools

The [Skills CLI](https://github.com/vercel-labs/skills) discovers the five skills under `skills/`. From your project:

```bash
npx skills add Vargha-Kh/Persona-Agents-Team
```

Useful flags (from `npx skills add --help`):

```bash
# Install for a specific coding agent (cursor, claude-code, codex, gemini-cli, …)
npx skills add Vargha-Kh/Persona-Agents-Team -a cursor

# Install globally (user-level) instead of in this project
npx skills add Vargha-Kh/Persona-Agents-Team -g

# List the skills without installing
npx skills add Vargha-Kh/Persona-Agents-Team --list
```

Then install Superpowers `brainstorming`, which `mad-scientist` requires:

```bash
npx skills add obra/superpowers --skill brainstorming
```

Or copy `vendor/superpowers-brainstorming/` next to the other skills and name the folder `brainstorming`.

### Grok Bot

Add the five folders in `skills/` as skills on the bot. Also add Superpowers `brainstorming`, or copy `vendor/superpowers-brainstorming/` as a `brainstorming` skill.

### Manual copy

Copy `skills/*` into the client's skills directory. The Skills CLI documents these project paths: Cursor, Codex, Gemini CLI, OpenCode and Cline all read `.agents/skills/`. Global paths differ by client (for example `~/.cursor/skills/`, `~/.agents/skills/` for Codex and Cline, `~/.gemini/skills/`, `~/.config/opencode/skills/`). Copy `vendor/superpowers-brainstorming/` as `brainstorming` into the same place, or install Superpowers as above.

## How to use

1. Install the skills (see [Install](#install)). Details and client-specific paths are in [docs/architecture/portability.md](docs/architecture/portability.md).
2. Start each piece of work by loading `team-protocol`, then the character for the current phase.
3. When the harness is built: `team-run init` in your project creates `.team/`, and every state change goes through `team-run` so the rules are enforced in code. Without the harness, the same rules apply as written instructions.

## Repo map

```
README.md                         this file
AGENTS.md                         rules for agents working on this repo
docs/superpowers/specs/
  2026-11-19-persona-agents-team-design.md   full approved design spec
docs/architecture/
  overview.md                     components, sequence, task state machine (mermaid)
  harness.md                      team-run: what it owns and how
  retry-and-loops.md              transport vs strategy retries, safe loops
  anti-cheat.md                   hard guardrails and how they are enforced
  state-and-handoff.md            state.json, handoff packet, trace line (examples)
  memory-and-lessons.md           per-project lessons, approved promotion to playbooks
  evaluation.md                   how the framework itself is measured
  portability.md                  separate agents vs phases; adapters
  research.md                     findings and citations behind the design
skills/
  team-protocol/                  shared protocol skill
  anxious-manager/                orchestrator
  paranoid-qa/                    verifier
  drill-sergeant-executor/        executor
  mad-scientist/                 framer, problem solver, lessons curator
    (each: SKILL.md, README.md, references/playbook.md)
vendor/superpowers-brainstorming/ MIT copy of Superpowers brainstorming, pinned
scripts/build-openbot-zip.py      builds dist/persona-agents-team-openbot.zip
.github/workflows/release.yml     attaches the zip to v* GitHub Releases
harness/README.md                 planned team-run harness (no code yet)
```

## Key links

- Design spec: [docs/superpowers/specs/2026-11-19-persona-agents-team-design.md](docs/superpowers/specs/2026-11-19-persona-agents-team-design.md)
- Architecture overview: [docs/architecture/overview.md](docs/architecture/overview.md)
- Anti-cheat rules: [docs/architecture/anti-cheat.md](docs/architecture/anti-cheat.md)
- Harness plan: [harness/README.md](harness/README.md)
