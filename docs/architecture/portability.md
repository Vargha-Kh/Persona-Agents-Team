# Portability

The framework must work in any client that reads skills, and with or without the harness.

## Skills format

All five skills follow the [Agent Skills specification](https://agentskills.io/specification): a folder with `SKILL.md` (YAML frontmatter `name` and `description`, Markdown body under 500 lines), plus optional `references/` and `scripts/`. Progressive disclosure keeps context small: clients load only names and descriptions up front, the body when a skill activates, and references on demand.

## Installing

The README's [Install](../../README.md#install) section is the short version. This table is the same information with the client-specific paths.

| Client | How to install |
|---|---|
| OpenBot | Import `persona-agents-team-openbot.zip` (from GitHub Releases, or build it with `python3 scripts/build-openbot-zip.py`) at **Server settings → Import**. This creates the four agents, a **Persona Agents Team** group chat with the manager as lead, and a bundled `brainstorming` skill for the mad scientist. |
| Cursor, Claude Code, Codex, Gemini CLI and other [Skills CLI](https://github.com/vercel-labs/skills) clients | `npx skills add Vargha-Kh/Persona-Agents-Team` from your project. The CLI discovers the five skills under `skills/`. Use `-a` to target a coding agent (`-a cursor`, `-a claude-code`, `-a codex`, `-a gemini-cli`); use `-g` for a user-level install. The repo is private, so the CLI needs your existing Git or GitHub CLI authentication. |
| Grok Bot | Add the five folders in `skills/` to the bot's skills. |
| Manual copy | Copy `skills/*` into the client's skills directory. The Skills CLI documents `.agents/skills/` as the project path for Cursor, Codex, Gemini CLI, OpenCode and Cline. Global paths differ: Cursor uses `~/.cursor/skills/`, Codex and Cline use `~/.agents/skills/`, Gemini CLI uses `~/.gemini/skills/`, OpenCode uses `~/.config/opencode/skills/`. |
| Plain LLM API | The harness's `llm-api` adapter loads `SKILL.md` bodies as system prompts per role |

**Dependency.** `mad-scientist` requires the [Superpowers](https://github.com/obra/superpowers) `brainstorming` skill. The OpenBot zip already includes a vendored copy (see `vendor/superpowers-brainstorming/`, pinned in that folder's `SOURCE.md`). For every other install, run `npx skills add obra/superpowers --skill brainstorming`, or copy `vendor/superpowers-brainstorming/` next to these skills and name the folder `brainstorming`. Without it, `mad-scientist` logs that it is missing and follows its written-out fallback flow.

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
