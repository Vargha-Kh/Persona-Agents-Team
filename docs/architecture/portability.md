# Portability

The framework must work in any client that reads skills, and with or without the harness.

## Skills format

All five skills follow the [Agent Skills specification](https://agentskills.io/specification): a folder with `SKILL.md` (YAML frontmatter `name` and `description`, Markdown body under 500 lines), plus optional `references/` and `scripts/`. Progressive disclosure keeps context small: clients load only names and descriptions up front, the body when a skill activates, and references on demand.

## Installing

| Client | Where the skills go |
|---|---|
| Grok Bot | Add the five folders to the bot's skills (or import this repo as a skill source) |
| OpenBot | Copy the folders into the bot's skills directory |
| Cursor | Copy into the project's or user's skills directory (for example `.cursor/skills/`) |
| Any other skills-capable client | Its skills directory; nothing in the skills is client-specific |
| Plain LLM API | The harness's `llm-api` adapter loads `SKILL.md` bodies as system prompts per role |

**Dependency.** `mad-scientist` requires the [Superpowers](https://github.com/obra/superpowers) `brainstorming` skill. Install Superpowers in the same client (or copy its `skills/brainstorming` folder next to these skills). Without it, `mad-scientist` logs that it is missing and follows its written-out fallback flow.

## Run modes

**Separate agents.** Each character is its own agent with `team-protocol` and its role skill loaded. The harness dispatches handoff packets between them. Only read-only research runs in parallel; one executor works on a deliverable at a time.

**Phases of one agent.** A single agent loads `team-protocol` and switches role skills at each handoff: scientist, then manager, then executor, then QA, then manager. It still writes each handoff packet and goes through `team-run` for every transition, so the contract is identical. QA's hidden checks still require a separate clean workspace; in this mode the harness runs them as a separate process the agent cannot read, and the agent sees only the verdict.

## Adapters

The harness core talks to one interface; adapters implement it per runtime:

| Adapter | Drives |
|---|---|
| `grok_bot` | Grok Bot agents and subagents |
| `openbot` | OpenBot agents |
| `cursor` | Cursor agents |
| `llm_api` | Any chat-completions style API, with the role's `SKILL.md` as the system prompt |

Interface: `run(role, packet) -> result`, `usage() -> tokens and time`, `emit_status(line)`, `probe(step) -> applied | not_applied | unknown`. The transport retry layer wraps every call. No vendor SDK is imported by the core.

## Without the harness

Every rule is also written in the skills, and the `.team/` files can be kept by hand in the same formats. Use this only where the harness cannot run; enforcement is then advisory.
