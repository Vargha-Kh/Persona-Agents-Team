# Memory and lessons

The team learns at two levels: **per-project lessons** that accumulate automatically, and **global per-role playbooks** that change only when the user approves.

## Per-project: `.team/lessons.md`

- Written by the **mad-scientist** in its retrospective after every task (passed, failed or blocked).
- Small, dated, self-contained entries. Each entry has helpful and harmful counters.
- **Incremental, ACE-style:** the scientist appends new entries and updates counters or merges duplicates as small deltas. The file is **never rewritten wholesale**, which avoids the "context collapse" that full rewrites cause (see [research.md](research.md#memory-and-self-improvement)).
- Roles load the relevant entries (by role tag) at the start of a task. When an entry helps, its `helpful` counter goes up; when following it caused a defect, `harmful` goes up.

### Entry format

```markdown
## L-0007 | 2026-11-19 | role: paranoid-qa | task: T-003
helpful: 3 | harmful: 0 | status: active
**Lesson:** For CLI deliverables, rerun with an empty config directory; two executors passed only because of a cached config.
**Evidence:** trace seq 311-318; defect D-3 on T-003.
**Applies when:** the deliverable reads user config files.
```

`status` is `active`, `merged-into:L-xxxx` or `retired` (harmful clearly outweighs helpful). Retiring only changes the entry's `status` field; entries are never deleted.

## Global: `skills/<role>/references/playbook.md`

1. The **anxious-manager** proposes promotions at the end of a run: entries with a strong helpful record and no recent harmful hits, and that are not project-specific.
2. The proposal goes to the **user**, listing each entry, its counters and the target role.
3. Only after the user approves does the harness append the entry to that role's `playbook.md`, with the approval recorded (`approved_by`, date, source project).
4. Playbooks are append-only; edits to existing entries go through the same proposal and approval.

Nothing reaches a global playbook without the user's approval.

## Procedures as scripts (Voyager-style)

When the same multi-step procedure keeps succeeding (for example a QA clean-environment rerun recipe), the scientist may propose turning it into a script under `skills/<role>/scripts/`, referenced from the role's `SKILL.md`. Proposal and approval work exactly like playbook promotions. Scripts are then part of the reusable skill library rather than prose the model must re-derive.

## What is not memory

- The trace is evidence, not memory. Lessons cite it.
- QA's hidden checks are never copied into lessons or playbooks.
