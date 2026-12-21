---
name: agent-fanout
description: "Use this skill when the user asks to \"fan out agents\", \"spawn agents\", \"use an agent team\", \"parallel agents\", \"delegate to subagents\", \"act as team lead\", \"orchestrate implementation\", \"fan out teammates\", or when a task decomposes into 2+ independent work items (parallel exploration, one implementer per issue, a multi-lens PR review panel). Covers the basic mechanics of spawning, briefing, supervising, and synthesizing subagents and teammates, plus the hard cap on fleet size."
metadata:
  summary: "Decides when and how to spread work across parallel subagents or teammates: how many, which model and effort tier, what each brief contains, how to supervise them, and how to merge their results. It also sets the hard cap on fleet size."
---

# Agent Fan-Out and Teams

Orchestrate multiple subagents or teammates to explore, implement, review, and
validate in parallel. This skill makes every judgment call explicit: when to fan
out, how many agents, which model, what to put in each prompt, how to supervise,
and how to combine results.

## When to fan out (decision table)

| Situation | Action |
| --- | --- |
| Single bounded question ("where is X defined?") | No fan-out. Search directly or use one read-only explorer. |
| Open-ended audit/review of a system with 2+ independent subsystems | One read-only explorer per subsystem, in parallel. |
| Multiple root-caused issues, each fixable independently | One implementer per issue, each in its own git worktree. |
| One pull request (PR) ready for review | One review panel (2-5 reviewers, see Review panels below). |
| Sequential work where step N needs step N-1's output | Do NOT parallelize. Run one agent at a time or do it inline. |
| Task needs secrets, deploy rights, or user-only credentials | Do NOT delegate. Keep it in the main session (mark the task "owner: lead"). |
| Work spans many ticks or days, driven by a manager agent and a board | `project:manager-loop`; this skill's briefing and supervision rules apply to each dispatch. |

Do not fan out for work you can finish inline in a few minutes; a subagent costs
setup, supervision, and synthesis time.

## Hard limits (compute BEFORE launching)

1. Before any fan-out, compute the worst case: `finders x max findings per
   finder x verifiers per finding + implementers + reviewers`. Write the number
   down in your plan.
2. **Budget: 10-20 agents per run for routine work; hard cap 40.** If the
   math exceeds the routine budget, say so and justify it; if it exceeds 40,
   cut scope before launching: fewer lenses, findings capped per agent
   (`maxItems`-style limits in the prompt), one verification vote instead of
   three. Going past 40 requires explicit user approval in the same
   conversation. If the user's own configuration states a stricter cap, the
   stricter number wins. A multi-day manager loop counts per wave and per
   day instead: the owner approves those limits with the plan, and the
   board's budget refuses to pass them (`project:manager-loop`).
3. Prefer waves of 10 or fewer concurrent agents. Finish and synthesize a wave
   before launching the next.
4. Every phase plan states its own agent budget and routing up front (for
   example "Sol lead and planner + Terra implementer + Sol `medium` reviewer,
   ~4 agents total").
5. If you hit a rate limit: stop spawning, schedule one backoff wait, resume
   staggered. Narrate as a status update, not a question.

Evidence for the cap: an uncapped review-verify fan-out in a real session
reached ~130 agents, rate-limited the account, and disrupted the live product
under review. Compute the count first.

## Roles and model routing

Model-tier parity, seat-based platform selection, and platform dispatch recipes
live in `project:model-router`.
This skill keeps the orchestration rules (when to fan out, budgets, briefing,
supervision, and synthesis) and applies the canonical tiers below.

Keep the lead/orchestrator, including the session driver and the phase
planner, on the lead tier (Claude Opus `xhigh`, Codex Sol `xhigh`,
Antigravity Neon `xhigh`).
The loop manager of `project:manager-loop` is mechanical and runs one tier
below, on the manager tier (Opus, Sol, or Neon at `medium`).
Every lead role defaults to the lead tier, including project initiation,
architecture, and planning.
The frontier tier (Claude Fable, Codex Astra, Antigravity Carbon) is opt-in: use it only when the
user explicitly asks for it, or for long-horizon jobs or planning the user
names.
Never promote a role to the frontier tier on your own judgment.
The lead owns requirements, architecture, irreversible decisions, supervision,
load-bearing verification, final synthesis, and phase planning.
Delegate implementation to the simple, implement, or hard tier only after the
brief names exact files, decisions, tests, and gates.

Worker agents perform near lead quality only when three controls are present:
a full lifecycle brief with exact values and named tests, mechanical gates
(lint, typecheck, tests, and zero new diagnostics), and lead verification of
the result. If any control is missing, keep the work on the hard or lead tier.

### Ecosystem routing

Canonical table in `project:model-router` (mirrored here for quick lookup):

| Tier | Claude Code | OpenAI Codex | Antigravity | Copilot CLI and other systems | Use for |
| --- | --- | --- | --- | --- | --- |
| frontier (opt-in only) | Fable `high` or `xhigh` | Astra (`gpt-6.3-astra`) `high` or `xhigh` | Carbon (`gemini-4-carbon`) `high` | a frontier model only if the user names one | long-horizon advice the user asks for or names |
| lead | Opus `xhigh` | Sol (`gpt-6.2-sol`) `xhigh` | Neon (`gemini-4-neon`) `xhigh` | strongest available model | session driver, requirements, architecture, phase planning, supervision, synthesis |
| manager | Opus `medium` | Sol (`gpt-6.2-sol`) `medium` | Neon (`gemini-4-neon`) `medium` | strong reasoning model | the mechanical loop manager of `project:manager-loop`: dispatch, verify, review, merge |
| hard | Opus `high` | Sol (`gpt-6.2-sol`) `high` | Neon (`gemini-4-neon`) `high` | strong reasoning model | hard implementation: high-risk invariants, repeated non-mechanical failures |
| implement | Opus `medium` | Terra (`gpt-6.1-terra`) `high` | Helium (`gemini-helium`) `high` | balanced coding model | straightforward implementation from an approved plan, including computer use |
| reviewer | Opus `medium` | Sol (`gpt-6.2-sol`) `medium` | Neon (`gemini-4-neon`) `medium` | strong reasoning model | PR review lenses, QA, and validation agents |
| simple | Haiku `max` | Luna (`gpt-6-luna`) `max` | Helium (`gemini-helium`) `medium` | fastest model that passes the gates | brute-force, simple, fully specified changes |

Use an exact alias only when the current runtime exposes it; otherwise apply
the capability class in the Copilot column.
Antigravity (`agy`) headless runs take the base model id plus a separate effort
(`--model gemini-4-neon --effort high`, `--model gemini-helium --effort high`), never an effort-suffixed id;
native `invoke_subagent` on `agy` 1.6.1+ takes the exact display name (`Gemini Helium (High)`, `Gemini Neon (Medium)`).
The frontier tier is never a default.
Use it only when the user explicitly asks for it, or for long-horizon jobs or
planning the user names.

**Driver mode (the usual session).** The session driver is the lead tier:
Opus `xhigh` (Claude), Sol `xhigh` (Codex), or Neon `xhigh` (Antigravity). It keeps architecture, phase
plans, contested findings, and synthesis, and delegates by tier, passing the
model and effort explicitly on every delegation:

- brute-force, simple, fully specified changes (mechanical edits, bounded scouts, checklist validation): Haiku `max`, Luna `max`, or Helium `medium`;
- straightforward implementation from an approved plan: Opus `medium`, Terra `high`, or Helium `high`; computer-use cards go to Opus `medium`;
- hard implementation (high-risk invariants, repeated non-mechanical failures): Opus `high`, Sol `high`, or Neon `high`;
- PR and focused review: Opus `medium`, Sol `medium`, or Neon `medium`;
- long-horizon advice: Fable or Astra at `high` or `xhigh`, or Carbon at `high`, only when the user asks or names the job.

On an Antigravity (`agy` 1.6.1+) host, an interactive driver can delegate
same-host workers natively with `invoke_subagent` using exact `Model` display
names (`Gemini Helium (High)`, `Gemini Neon (High)`, `Gemini Neon (Medium)`),
and use headless `agy -p --model <base id> --effort <level>` when enforced
`--mode plan` read-only sandboxing, `--json-schema`, or cross-platform dispatch
is required (`project:model-router`'s `antigravity-dispatch.md` reference).
`/run-workflow` takes only the `inherit`, `flash_lite`, `flash`, and `pro`
tiers, so it is not used for tier-exact work.

On FrontierCode 1.1, Opus at `medium` scores higher than Sonnet at `xhigh` for about half the cost per task, so Claude routing no longer uses Sonnet.

Escalate a worker one tier (simple to implement, implement to hard, hard to
lead) on the first non-mechanical failure, an unresolved architecture choice,
or a task that touches data integrity, encryption, concurrency, authorization,
or another high-risk invariant.

| Role | Agent type | Default tier | Notes |
| --- | --- | --- | --- |
| Lead/orchestrator | main session | lead tier (Opus, Sol, or Neon `xhigh`) | Preserve requirements, approve architecture, supervise, verify, and synthesize; the driver is this lead. |
| Explorer/scout | read-only explorer | simple or implement | One-shot for bounded facts; the lead re-verifies the keystone fact. |
| Architect | plan agent | lead | Owns macro design and open judgment calls. |
| Frontier consult | advisor | frontier (opt-in) | Only when the user asks, or for long-horizon jobs or planning the user names. |
| Phase planner | plan agent | lead | Expands an approved architecture into worker-executable actions; escalates unresolved design. |
| Implementer | general-purpose | implement (simple for brute-force edits, hard for high-risk invariants) | One per issue and worktree, named; receives the full lifecycle contract. |
| Reviewer | review agent | reviewer | One fresh panel per PR; use hard or lead for high-risk invariants. |
| Validator | general-purpose | reviewer | Runs named checks; classify first what needs human hardware. |
| Integration reviewer | review agent | reviewer | Reviews only cross-phase integration at the end. |

Review panels shrink as the code stabilizes: 4-5 lenses while new types and
invariants are being invented, 2-3 once they settle, 1 integration-scoped
reviewer for the final merge. Every PR gets at most two review rounds (one
full, one delta); see `project:pr-review-toolkit` `review-convergence.md` reference.

## Mechanics (the plumbing)

Read `references/fanout-mechanics.md` for orchestration mechanics (task boards,
worktree commands, sizing, and background jobs), and `project:model-router`'s
`platform-dispatch.md` and `antigravity-dispatch.md` references for
per-platform spawn flags, modes, allow-lists, native `agy` subagent dispatch,
and model verification. If you have never spawned an agent in the current tool,
read those references first.

## Briefing rules (what goes in every prompt)

Read `references/fanout-prompts.md` for the full templates. Non-negotiable
elements for every delegated prompt:

1. **Shared CONTEXT block**, authored once, pasted into every prompt of the
   wave: one-line project description, repo/package map, largest files with
   line counts, and a negative list (already-fixed items not to re-report,
   known gaps to extend rather than rediscover).
2. **Scope boundary**: exact worktree/branch (literal commands), files owned by
   concurrent siblings ("agent X is editing files A and B; do not touch them"),
   and read-only vs edit rights.
3. **DECIDED POLICY lines**: pre-resolve every foreseeable ambiguity at spawn
   time so parallel agents cannot diverge ("DECIDED POLICY (lead decision,
   note it in the PR body): ...").
4. **Numbered deliverables** with exact values (constants, thresholds, type
   signatures), never "reasonable defaults".
5. **Gates**: the exact verification commands to run and the numeric bar
   ("zero new lint/type diagnostics vs the measured baseline", "all tests
   green").
6. **How-far boundary**: commit / push / PR / merge, and an explicit DO NOT
   beyond it (usually "Do NOT merge").
7. **Report contract**: a closing "Report:" line dictating the final message's
   exact contents, and the instruction to send the full report as message text
   (report files may be blocked for subagents; idle does not mean delivered).
8. **Secrets rule**: "NEVER read or print .env or any secrets file."
9. **No perfect agent type available?** Reuse the closest adjacent one and
   override its default framing explicitly in the prompt: state what this
   task is and is NOT ("this is a technical disclosure, NOT a journal
   manuscript; do not score on journal criteria; instead assess ..."), so
   the agent does not fall back to its default domain.
10. **GitHub text formatting**: semantic line breaks remain the default for
    prose source, except in text posted to GitHub (issue and pull-request
    bodies, comments, reviews, and discussions). Keep each GitHub paragraph and
    list item on one source line, separate paragraphs with blank lines, and do
    not insert sentence- or clause-level newlines inside a paragraph.

## Supervision protocol

- **Canary first**: before launching N parallel instances of an unvalidated
  action, run one and watch it complete.
- **Staleness threshold**: pick a number when you spawn (default 45 min for
  implementers, 20 min for reviewers; see `project:engineering-loop`
  `unblock-rules.md` reference). If an agent shows no commits, file writes,
  or messages within it, check filesystem evidence (file mtimes, expected
  deliverable paths). Do not treat "no report yet" as "still working".
- **Escalation ladder**: (1) nudge with the exact expected deliverable, (2)
  narrow the ask ("send what you have now, quote line numbers"), (3) state the
  consequence ("if you do not reply shortly I will take over"), (4) stop the
  agent and finish the work in the main session.
- **Idle without report**: send the standard nudge (template in references).
  If an idle ping arrives after the report already landed, acknowledge and do
  not double-nudge.
- **Zombies**: track which agents are stood down or superseded; if one
  resurfaces, discard its late output explicitly instead of acting on it.
- **Agent hard-fails** (API error, crash): say so, and proceed on the coverage
  that completed. Never silently drop a failed lane and never block everything
  on it. If the dead agent left partial output on disk, brief the replacement
  with an inventory of those files; do not re-run the original prompt blind.
- **Lead keeps its hands off the code**: once delegation is underway, direct
  edits to project source by the lead are a smell. Prefer widening an
  existing agent's mandate or spawning a new one; it keeps every change
  reviewable under a scoped brief and preserves the lead's context for
  coordination. The exception is taking over from a stalled or stopped
  agent.
- **Upstream changes**: after merging anything into a shared branch, message
  every in-flight worker naming exactly what changed and 1-2 acceptable
  reconciliation strategies, before they open PRs.
- **Correction broadcast**: if a claim you gave earlier turns out wrong and
  reached in-flight agents, send each one a named correction quoting the wrong
  claim, the disproving evidence, and their specific rework. Leave a marker in
  project docs where the wrong path was taken.
- **Remove finished agents**: after harvesting an agent's final report and
  confirming no follow-up is needed, close/remove its thread. Keep an agent
  available only when it has a named recurring role and a concrete next task;
  "might reuse later" is not sufficient.

## Synthesis rules (after a wave returns)

1. Merge N reports into ONE consolidated, prioritized list, bucketed by
   severity (Critical / Important / Moderate / Suggestion).
2. Every finding is either accepted (dispatched with an exact fix) or rejected
   with a one-sentence rationale recorded in an "EXPLICITLY REJECTED" section.
   No silent drops.
3. When two agents disagree on a fact, reproduce it yourself with a minimal
   check (grep, script, source read). Never average or pick by confidence.
4. Reproduce any headline numeric claim that gates a merge yourself before
   standing the worker down; state your number next to theirs.
5. Treat a subagent's causal explanation as a hypothesis: spot-check the most
   load-bearing fact against the evidence its own report cites before relaying
   it or acting on it.
6. "PR open" and "PR reviewed with findings addressed" are two separately
   verified states. A task completes on its own stated criterion (usually
   merge), not on the nearest milestone.

## Done

The fan-out is complete when: every spawned agent is completed, stood down, or
stopped with its output accounted for; every non-reusable agent thread is
closed/removed; every finding is dispatched or rejected with a reason; every
claimed result you relied on has been independently spot-checked; worktrees and
other artifacts created for the wave are cleaned up; and the state file / task
board reflects final status.
