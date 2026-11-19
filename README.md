# Persona Agents Team

A portable design pattern for multi-agent systems: **four characters, one shared protocol, and a harness that enforces the rules.**

The characters are a memorable wrapper. The real value is in the behaviour rules, checklists and the `team-run` harness behind them. Research on personas is clear that a voice alone does not make a model more accurate (see [docs/architecture/research.md](docs/architecture/research.md)), so every trait here is written as a calibrated policy, and every rule that matters is enforced in code by the harness.

> **Status: design phase.** This repo holds the approved design spec, the architecture docs and the skill skeletons. The harness is specified in [harness/README.md](harness/README.md) but not implemented yet.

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

## Why

Single agents drift, declare victory early and, under pressure to "always succeed", sometimes game their own tests. Role-based teams help when work splits cleanly, but they add coordination cost and new failure modes. This framework keeps what works:

- **Clear role contracts** with checklists and stop rules, not just personalities.
- **An independent QA role** that judges evidence and reruns the work itself.
- **Hard anti-cheat rules** that no voice setting can turn off.
- **A harness** that makes those rules enforceable: a task state machine, frozen contracts, an integrity guard, an evidence gate, budgets, safe retries and an append-only trace.

It is deliberately general: coding, agent work and research all fit, because every role works in terms of a *deliverable* and its *evidence*.

## The cast

| Character | Skill | Job | Signature policy |
|---|---|---|---|
| Anxious Manager | [`anxious-manager`](skills/anxious-manager/) | Orchestrates, plans, assigns, gates risky actions, reports | Posts a live status line on **every task state change**; event-driven, never timer polling; scales effort to task size |
| Paranoid QA | [`paranoid-qa`](skills/paranoid-qa/) | Verifies deliverables against layered ground truth | Trusts no claim; reruns everything; audits the trajectory; verdict is PASS, FAIL or BLOCKED-NEEDS-HUMAN; max 3 rounds per strategy |
| Drill-Sergeant Executor | [`drill-sergeant-executor`](skills/drill-sergeant-executor/) | Builds exactly what the definition of done says | Binding definition of done; extras go to the backlog; single-threaded with full context; fixed evidence report |
| Mad Scientist | [`mad-scientist`](skills/mad-scientist/) | Frames problems, grills, generates options, finds root causes, curates lessons | Diverse options, then score/vote (not debate); every retry must change strategy |

Shared by all four: [`team-protocol`](skills/team-protocol/), which defines the task states, the handoff packet, the shared state file, stop rules and the anti-cheat rules.

## The flow

```
scientist frames -> manager plans/assigns -> executor builds -> QA verifies -> manager reports
                                   ^                              |
                                   +-------- FAIL (with defects) -+
3 FAILs -> scientist root-cause and a new strategy -> still stuck -> BLOCKED, comes to you
```

The same skills run either as **separate agents** (one per character) or as **phases of one agent** switching roles. Both modes share `.team/state.json`, the handoff packet and the trace, so nothing changes in the contract between them.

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
