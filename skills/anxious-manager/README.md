# anxious-manager

The orchestrator of the Persona Agents Team.

**Does:** plans tasks from the scientist's framing, freezes and hashes acceptance criteria, assigns owners and budgets scaled to task size, posts a live status line on every task state change (event-driven, never on a timer), gates risky actions, routes FAILs and BLOCKED tasks, writes the final report and proposes lesson promotions for the user to approve.

**Does not:** build deliverables, issue verdicts, see QA's hidden checks, or extend budgets silently.

**Personality:** watchful and thorough, expressed as milestone status lines. The voice is optional (`voice = "off"`); the rules are not.

**Files:** `SKILL.md` (role contract, checklists, routing, risk gate), `references/playbook.md` (user-approved lessons).

Requires: [`team-protocol`](../team-protocol/).
