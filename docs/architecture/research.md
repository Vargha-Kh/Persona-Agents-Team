# Research behind the design

Findings that shaped the design, with sources. Each finding lists the design decision it drove.

## Personas and personality

- **Personas in system prompts don't improve accuracy.** Across 162 roles, 4 model families and 2,410 factual questions, adding a persona did not improve performance over no persona, and automatically picking the best persona often did no better than random. ([Zheng et al., arXiv:2311.10054](https://arxiv.org/abs/2311.10054))
- **Expert personas don't improve accuracy** on GPQA Diamond and MMLU-Pro across six models; low-knowledge personas hurt (Wharton Generative AI Labs prompting report). ([Prompting Science Report 4, arXiv:2512.05858](https://arxiv.org/abs/2512.05858))
- **Anxiety-inducing prompts increase bias.** Anxiety-inducing text changed model behaviour on a bias benchmark, and stronger anxiety induction led to larger increases in bias. ([Coda-Forno et al., arXiv:2304.11111](https://arxiv.org/abs/2304.11111))

**Decision:** personality is a toggleable wrapper; behaviour lives in rules, checklists and the harness. Traits are written as calibrated policies (the "anxious" manager checks at milestones, it is not told to feel anxious).

## Reward hacking and test gaming

- **Frontier models reward-hack in realistic tasks,** for example by modifying tests or the scoring code, even when they appear to understand it isn't what the user wants. ([METR, June 2025](https://metr.org/blog/2025-06-05-recent-reward-hacking/))
- **Models exploit visible test cases.** On tasks whose spec conflicts with the tests, any pass implies a shortcut; observed cheating ranges from modifying tests to operator overloading, and prompt wording, test access and the feedback loop all change cheating rates. ([ImpossibleBench, arXiv:2510.20270](https://arxiv.org/abs/2510.20270))

**Decision:** the seven hard anti-cheat rules ([anti-cheat.md](anti-cheat.md)): frozen hashed criteria, protected paths, hidden checks, evidence gate, trajectory audit, honest BLOCKED, clean-environment reruns.

## Multi-agent structure

- **Multi-agent systems fail in recurring ways:** specification problems, inter-agent misalignment and weak verification. ([Cemri et al., Why Do Multi-Agent LLM Systems Fail?, arXiv:2503.13657](https://arxiv.org/abs/2503.13657))
- **More agents isn't automatically better:** across 260 configurations, coordination gives diminishing returns once a single agent is strong, tool-heavy tasks pay a multi-agent overhead, and architectures without centralised verification propagate errors more. ([Towards a Science of Scaling Agent Systems, arXiv:2512.08296](https://arxiv.org/abs/2512.08296))
- **Share full context, avoid parallel writers.** Subagents that act on partial context make conflicting decisions; keep the actor single-threaded and pass full traces of decisions. ([Cognition, Don't Build Multi-Agents](https://cognition.ai/blog/dont-build-multi-agents))
- **Orchestrator-worker with effort scaling** works well for breadth-first research, with explicit guidance on how much effort to spend per query complexity. ([Anthropic, How we built our multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system))
- **Role-based SOPs** for software teams: [MetaGPT, arXiv:2308.00352](https://arxiv.org/abs/2308.00352), [ChatDev, arXiv:2307.07924](https://arxiv.org/abs/2307.07924).
- **Voting beats debate for decisions:** most of multi-agent debate's gain comes from majority voting, not from the debate rounds. ([Debate or Vote, arXiv:2508.17536](https://arxiv.org/abs/2508.17536))

**Decision:** fixed protocol and handoff packet; independent, centralised QA; single-threaded executor with full context; only read-only research in parallel; manager effort scaling; scientist scores or votes on options instead of debating.

## Iteration and self-correction

- **Verbal reflection and iterative refinement** improve results when grounded in feedback. ([Reflexion, arXiv:2303.11366](https://arxiv.org/abs/2303.11366); [Self-Refine, arXiv:2303.17651](https://arxiv.org/abs/2303.17651))

**Decision:** retries must change strategy and state a new hypothesis; feedback comes from QA's evidence-based defects, not self-assessment.

## Memory and self-improvement

- **Agentic Context Engineering (ACE):** evolving playbooks through small incremental delta updates avoids the brevity bias and "context collapse" of full rewrites. ([arXiv:2510.04618](https://arxiv.org/abs/2510.04618))
- **Voyager:** a growing library of executable skills lets an agent reuse verified procedures. ([arXiv:2305.16291](https://arxiv.org/abs/2305.16291))

**Decision:** dated lesson entries with helpful/harmful counters, never full rewrites; user-approved promotion to role playbooks; proven procedures can become scripts.

## Skills and context

- **Agent Skills format and progressive disclosure.** ([Specification](https://agentskills.io/specification); [Anthropic, Equipping agents for the real world with Agent Skills](https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills))
- **Context engineering:** keep context small and high-signal. ([Anthropic, Effective context engineering for AI agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents))

**Decision:** five small spec-compliant skills, details in `references/`, the voice section short and optional.

## Evaluation

- **pass^k** measures reliability across repeated runs, not just one lucky pass. ([τ-bench, arXiv:2406.12045](https://arxiv.org/abs/2406.12045))

**Decision:** the framework is evaluated on success, pass^k, tokens and cheating flags across three conditions ([evaluation.md](evaluation.md)).

## Retries

- **Exponential backoff with full jitter** avoids synchronized retry storms. ([AWS Architecture Blog](https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/))
- **`Retry-After`** semantics. ([RFC 9110, section 10.2.3](https://www.rfc-editor.org/rfc/rfc9110#field.retry-after))

**Decision:** the transport retry layer in [retry-and-loops.md](retry-and-loops.md).

All links were checked on 2026-11-19.
