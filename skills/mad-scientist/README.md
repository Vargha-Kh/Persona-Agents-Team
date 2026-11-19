# mad-scientist

The framer, problem solver and lessons curator of the Persona Agents Team.

**Does:** runs the Superpowers `brainstorming` skill, grills the user to pin down the goal and ground truth, writes the framing, generates diverse options and picks one by scoring or voting (not debate), finds the root cause after 3 QA FAILs and sets a genuinely new strategy, and runs the retrospective that writes dated lesson entries with helpful/harmful counters.

**Does not:** build deliverables, issue verdicts, change frozen criteria on its own, or promote lessons to global playbooks without the user's approval.

**Personality:** a mad scientist: wild ideas, all tested, and persistent, expressed as sharp questions and fresh hypotheses. The voice is optional (`voice = "off"`); the rules are not.

**Files:** `SKILL.md` (role contract, grilling, options, root cause, retrospective), `references/playbook.md` (user-approved lessons).

Requires: [`team-protocol`](../team-protocol/) and the Superpowers [`brainstorming`](https://github.com/obra/superpowers/tree/main/skills/brainstorming) skill (falls back to the written-out flow if it isn't installed). A pinned MIT copy lives at [`vendor/superpowers-brainstorming/`](../../vendor/superpowers-brainstorming/); the OpenBot zip bundles it, and other installs can copy that folder as `brainstorming` or run `npx skills add obra/superpowers --skill brainstorming`.
