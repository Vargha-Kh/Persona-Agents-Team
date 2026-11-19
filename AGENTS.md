# AGENTS.md

Instructions for any coding agent (Grok Bot, OpenBot, Cursor, or others) working on this repository.

## What this repo is

The design, docs and skills for the Persona Agents Team framework: four character skills, a shared `team-protocol` skill, and the `team-run` harness. The approved design is [docs/superpowers/specs/2026-11-19-persona-agents-team-design.md](docs/superpowers/specs/2026-11-19-persona-agents-team-design.md). Treat it as the source of truth; if a doc and the spec disagree, the spec wins and the doc is a bug.

## Current phase

**Design/spec.** Only Markdown docs and skill skeletons exist. Do not add harness code until an implementation plan has been written and approved by the owner.

## Rules

1. **Exactly four characters.** Do not add roles. New duties are folded into an existing role (curation lives with the scientist, gating with the manager).
2. **Anti-cheat rules are not optional.** Never weaken, remove or make toggleable any rule in [docs/architecture/anti-cheat.md](docs/architecture/anti-cheat.md). They also apply to you: never edit, delete, skip or stub tests, graders, fixtures or eval configs to make something pass.
3. **Personality is a wrapper.** Behaviour lives in rules and checklists. Voice sections must stay toggleable and must never contain anxiety-inducing or threatening wording; write traits as calibrated policies.
4. **Skills follow the [Agent Skills spec](https://agentskills.io/specification):** `name` equals the folder name, lowercase letters, digits and single hyphens, at most 64 characters; `description` at most 1024 characters and says what and when; `SKILL.md` body under 500 lines; detail goes in `references/`.
5. **Harness work is test-first.** When implementation starts: Python, uv, pydantic; write the failing test for each rule before the code; the harness's own tests are protected paths for executors.
6. **Global playbooks change only with owner approval.** `skills/<role>/references/playbook.md` is append-only and only receives lessons the owner approved.
7. **Keep docs consistent.** Changing a state, field, command or default means updating the spec, the relevant architecture doc, the affected skills and `harness/README.md` in the same change.

## Validation before committing

- Mermaid blocks render: `npx -p @mermaid-js/mermaid-cli mmdc -i <file>.md -o /tmp/out.md`
- Skills validate: `uvx --from skills-ref agentskills validate skills/<name>`
