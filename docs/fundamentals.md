# Fundamentals

Every plugin in this marketplace is built from the same small set of building blocks: skills, agents, and (for the tools that reach outside the agent) Model Context Protocol (MCP) servers.
This page explains what each one is for and when to reach for which, how skills and commands trigger, what differs between the four supported agents, how work is routed to model tiers, and how the review, epic, and manager loops run.

## Plugin anatomy

![Plugin ecosystem: a plugin bundles skills, hooks, agents, and MCP servers around the always-loaded CLAUDE.md/AGENTS.md and auto memory](assets/diagrams/plugin-ecosystem.svg)

A plugin is a bundle of **skills**, **hooks**, **agents**, and **MCP servers**, installed alongside the always-loaded project instructions (`CLAUDE.md`/`AGENTS.md`) and, in Claude Code, auto memory.
This marketplace's plugins mostly ship skills, plus a handful of bundled agents for review and quality assurance (QA) surfaces (see [`project:pr-review-toolkit`](plugins/project.md), [`grant:grant-review`](plugins/grant.md), [`grant:grant-figure-qa`](plugins/grant.md), [`manuscript:paper-review`](plugins/manuscript.md), [`manuscript:humanizer`](plugins/manuscript.md), [`project:security-audit`](plugins/project.md), [`figures:figure-qa`](plugins/figures.md), and the neuroinformatics Brain Imaging Data Structure (BIDS) validator), the `project` plugin's dependency-auditor and release-prep agents, and the `manuscript` plugin's lit-review strand collector.
None of them ships active hooks or MCP servers (the `project` plugin scaffolds an opt-in Antigravity hooks template, see [Project](plugins/project.md)); the `project` plugin also ships five commands for explicit orchestration (see [Skills vs. commands](#skills-vs-commands)).

## Anatomy of a skill

![Anatomy of a skill: SKILL.md is the required entry point, with optional references/, scripts/, and assets/ folders loaded only when needed](assets/diagrams/skill-anatomy.svg)

A skill is one required file plus three optional folders, each loaded only when needed:

- **`SKILL.md`**: the entry point, always read first when the skill triggers.
  Its frontmatter (`name` + `description`) is the trigger; the body is the lean, always-loaded instructions.
- **`references/`**: detailed docs, loaded only when the skill's body points at them.
- **`scripts/`**: code that gets executed, not read; token-free once written.
- **`assets/`**: templates, icons, and fonts used in the skill's output.

In short: a skill is knowledge, packaged so it loads only when it is relevant.

## Skill vs. agent

![Skill vs agent: a skill loads knowledge into the current conversation; an agent is a worker with its own context window that returns a result](assets/diagrams/skill-vs-agent.svg)

Both are triggered by the agent runtime, but they differ in where the work happens:

- A **skill** loads knowledge into the conversation you're already in; the model keeps working, with the procedure in hand.
- An **agent** is a worker with its own context window, its own tools, and (optionally) its own model.
  You delegate a scoped job to it; it returns a result.

Reach for an agent when the work is isolated, repeatable, or runs in parallel (fan-out reviews, QA passes, background validation).
A skill keeps the procedure with you when the work benefits from staying in the main conversation.

When a plan outlives one session, `project:agent-fanout` covers delegation inside a session, and [`project:manager-loop`](plugins/project.md#manager-loops) covers hands-off execution across many ticks, short scheduled passes in which the manager checks and advances the work: a lead-tier model writes the plan, a mechanical manager dispatches worker agents and verifies their results, and a Markdown board carries the state.

## Skill vs. MCP

![Skill vs MCP: a skill teaches the agent with tools it already has; an MCP server wires in new tools to external systems](assets/diagrams/mcp-wire.svg)

A skill teaches the agent using tools it already has.
An **MCP server** gives it new tools by wiring to something outside the agent entirely: a database, a web API, a browser, or an external application like MATLAB/EEGLAB.
If the job needs to reach the outside world, it's an MCP server's job, not a skill's.

## How a skill triggers

You never call a skill by name for everyday work.
When you describe a task, the agent compares your words with the `description` line in each installed skill's frontmatter, and it loads the skill whose description matches.
That is why each description in this marketplace reads like a list of phrases a person might say, such as "review this PDF" or "find citations."

Loading is progressive, so installing many skills costs little:

1. At startup the agent reads only each skill's name and description.
2. When a request matches, it reads that skill's `SKILL.md` body.
3. It opens files in `references/`, or runs files in `scripts/`, only when the body points to them for the step at hand.

If a skill does not trigger, name the task more plainly ("search for papers on ...") or ask for the skill by name ("use the opencite skill").

## Skills vs. commands

This marketplace is skills-first: most work needs no explicit invocation step.
Commands exist only where a workflow needs an explicit `/command args` entry point: project init, epic/sprint management, and version bumps.

For example, once the `manuscript` plugin is installed, saying "review this manuscript at paper.pdf as a peer reviewer" triggers the `paper-review` skill directly.
There is no `/review-paper` command to remember or look up.

The `project` plugin ships five commands: `/init-project`, `/update-rules`, `/epic-dev`, `/epic-status`, and `/release-prep`.
Not every agent has commands:

- **Claude Code** and **GitHub Copilot CLI** (command-line interface) expose them as slash commands.
- **Codex** has skills only; ask in plain words ("start an epic for issue 42") and the matching skill, such as `epic-dev`, runs the same workflow.
- **Antigravity** (`agy`) converts each command into a skill named `project-cmd-<name>`, such as `project-cmd-epic-dev`.

## What differs per platform

One set of skills serves all four agents; each agent registers them its own way.
[Install](install.md) has the exact commands, and [Cross-Agent Compatibility](cross-agent-compatibility.md) has the sources.

| Feature | Claude Code | Codex | Antigravity (`agy`) | Copilot CLI |
| --- | --- | --- | --- | --- |
| Plugin install | one plugin at a time from the marketplace | one plugin at a time from the marketplace | all eight at once from the repository URL | one plugin at a time from the marketplace |
| Skills | yes, auto-triggered | yes, auto-triggered | yes, auto-triggered or `/<skill-name>` | yes, auto-triggered |
| Commands | yes, five slash commands | no; skills only | converted to `project-cmd-<name>` skills | yes, five slash commands |
| Bundled agents | yes, loaded from each plugin's `agents/` | no | copied but not loaded | yes, loaded from `agents/templates/*.agent.md`, with no pinned model |
| Native agent templates | not needed | opt-in Tom's Obvious Minimal Language (TOML) files in `agents/templates/`, copied to `~/.codex/agents/` | opt-in files installed by `project-install-agy-agents` | `agents/templates/*.agent.md`, exposed by the plugin manifest |
| Hooks | none shipped | none shipped | none active; `project` offers an opt-in `.agents/hooks.json` template | none shipped |

On Claude Code and Copilot CLI, the review and quality assurance agents run in their own context; only Claude Code pins their model.
On Codex and Antigravity, the same skills use the opt-in agent templates once installed, run headless processes, or run the procedure inline.

The [Reference](reference/index.md) lists every skill, agent, command, and helper script in each plugin, with the platforms each runs on and any pinned model.

## Model tiers and effort levels

Agents that delegate work (to pull request (PR) reviewers, implementers, or a loop manager) pick a model for each job by tier.
A tier names a model family and an effort level, which sets how long the model reasons before it answers: `medium`, `high`, `xhigh` (extra high), or `max`.
The table is the canonical routing table from the `project:model-router` skill (mirrored in `project:agent-fanout` and `project:manager-loop`); Copilot CLI and other systems keep the same tiers with whatever models they expose.

| Tier | Claude Code | OpenAI Codex | Antigravity | Copilot CLI and other systems | Use for |
| --- | --- | --- | --- | --- | --- |
| frontier (opt-in only) | Fable `high` or `xhigh` | Astra (`gpt-6.3-astra`) `high` or `xhigh` | Carbon (`gemini-4-carbon`) `high` | a frontier model only if the user names one | long-horizon advice the user asks for or names |
| lead | Opus `xhigh` | Sol (`gpt-6.2-sol`) `xhigh` | Neon (`gemini-4-neon`) `xhigh` | strongest available model | session driver, requirements, architecture, phase planning, supervision, synthesis |
| manager | Opus `medium` | Sol (`gpt-6.2-sol`) `medium` | Neon (`gemini-4-neon`) `medium` | strong reasoning model | the mechanical loop manager of `project:manager-loop`: dispatch, verify, review, merge |
| hard | Opus `high` | Sol (`gpt-6.2-sol`) `high` | Neon (`gemini-4-neon`) `high` | strong reasoning model | hard implementation: high-risk invariants, repeated non-mechanical failures |
| implement | Opus `medium` | Terra (`gpt-6.1-terra`) `high` | Helium (`gemini-helium`) `high` | balanced coding model | straightforward implementation from an approved plan, including computer use |
| reviewer | Opus `medium` | Sol (`gpt-6.2-sol`) `medium` | Neon (`gemini-4-neon`) `medium` | strong reasoning model | PR review lenses, QA, and validation agents |
| simple | Haiku `max` | Luna (`gpt-6-luna`) `max` | Helium (`gemini-helium`) `medium` | fastest model that passes the gates | brute-force, simple, fully specified changes |

In short: the session you talk to is the lead; it plans and checks, and it hands bounded work down the ladder with the model and effort named explicitly.
The frontier tier is never a default; use it only when you ask for it.
Antigravity headless runs take the base model id plus a separate effort (`--model gemini-helium --effort high`, `--model gemini-4-neon --effort high`), while interactive `agy` 1.6.1+ subagents (`invoke_subagent`) take the exact display name (`Gemini Helium (High)`, `Gemini Neon (Medium)`).

## Cross-agent design

Every skill in this marketplace is written once and shared across Claude Code, Codex, Copilot CLI, and Antigravity, with thin per-runtime manifests pointing at the same `skills/` trees (Antigravity converts the Claude manifests on install).
See [Cross-Agent Compatibility](cross-agent-compatibility.md) for exactly how each runtime discovers and registers plugins, skills, commands, and agents.

Want to build your own plugin on top of these patterns?
The [Agentic Research Course](https://courses.osc.earth/agentic-research/) week 10, "Building Your Own Plugins," walks through skills, hooks, agents, and MCP integration end to end.

## The review loop

Every PR, a proposed change to a repository on GitHub, is reviewed before it merges, by `project:pr-review-toolkit`.
A fresh reviewer, with no memory of writing the change, reads the diff through lenses such as code quality, tests, error handling, and comments.
Each finding gets one outcome: fixed, rejected with a reason, or filed as an issue when it concerns code the PR did not touch.

A PR gets at most two review rounds:

1. a full review of the whole change;
2. a review of only the fix commits, and only when the first round's findings or fixes were substantial.

There is never a third round; the PR merges once its checks pass.

## The epic loop

Large work runs as an epic, through `project:epic-dev`:

1. One epic issue is split into phase issues, and an epic branch is created.
2. Each phase is built in its own git worktree, a second checkout of the repository on disk, and opened as a phase PR into the epic branch.
3. Each phase PR is reviewed and merged into the epic branch.
4. When every phase has merged, a seam review checks the whole epic for work that fell between the already-reviewed PRs, and for goals, changelog, and version numbers that do not match what landed.
5. The epic branch merges into the main branch.

By default, approving the epic plan also approves each phase's plan and the merge of each reviewed phase PR into the epic branch.
The one default question comes at the end: after the seam review, the agent asks before merging the epic into the main branch.
You can ask for approval of every phase instead.

## The manager loop

For a plan that runs for days, `project:manager-loop` runs it hands-off.
A lead-tier model writes the plan; a manager-tier agent then works in ticks, and each tick dispatches workers, checks their results by observation, has each PR reviewed, and merges it.
A Markdown board is the single record of state, and the manager writes questions for you there first.

See the [Project](plugins/project.md) plugin page for [epics and worktrees](plugins/project.md#epics-phases-and-worktrees) and [manager loops](plugins/project.md#manager-loops).
