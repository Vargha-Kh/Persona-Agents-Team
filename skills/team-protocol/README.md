# team-protocol

The shared contract for the Persona Agents Team. Every character loads it before its own skill.

**Defines:** task states and legal transitions, field ownership in `.team/state.json`, the handoff packet, the evidence report, the live status line, transport vs strategy retries, stop rules, the seven hard anti-cheat rules, risky-action gating and the memory rules.

**Use it when:** any work is done by the team, in either run mode (separate agents, or phases of one agent), or whenever something under `.team/` is read or written.

**Files:**

- `SKILL.md`: the protocol.
- `references/playbook.md`: user-approved lessons that apply to all roles.

Design background: [docs/architecture/overview.md](../../docs/architecture/overview.md), [docs/architecture/state-and-handoff.md](../../docs/architecture/state-and-handoff.md).
