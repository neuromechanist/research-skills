# Project

The `project` plugin is the marketplace's development-lifecycle toolkit: initialization, tracked cross-agent project memory, cross-agent user instructions, tiered model routing, epic/sprint workflow, pull request (PR) review, continuous integration and delivery (CI/CD) scaffolding, and core engineering workflows for onboarding, planning, implementation, debugging, multi-agent orchestration, and hands-off execution of approved plans.
Use it to set up a repository for artificial intelligence (AI) coding agents, to ship one change or a multi-phase feature with reviewed PRs, and to run a long plan with a manager agent.
The task guides [Run an epic](../guides/run-an-epic.md) and [Run a manager loop](../guides/run-a-manager-loop.md) walk through the two largest workflows step by step.

## Epics, phases, and worktrees

Complex, multi-phase features are epics: one epic issue, broken into phase sub-issues, each developed in its own git worktree so phases can run in parallel without stepping on each other's working tree.

![Epic branching: main branches to an epic branch, which branches into phases P1 through P6, which integrate back into the epic branch before merging to main](../assets/diagrams/epic-branching.svg)

Each phase gets its own worktree, checked out from the epic branch, so you can have several phases in progress on disk at once:

![Worktree layout: main, epic-hbn, and per-phase feature worktrees (feature/epic-hbn-phase1, feature/epic-hbn-phase2) checked out side by side](../assets/diagrams/worktree.svg)

Each phase PR is reviewed by `pr-review-toolkit` (at most two rounds) and merged into the epic branch; a `seam` review checks the whole epic before it merges into the base branch.
By default, approving the epic plan also approves each phase plan and each reviewed phase merge, and the one question comes before the final merge.

The same epic → sub-issue → worktree shape generalizes beyond code changes.
`epic-dev` is the entry point other skills delegate to when they need git-tracked, parallelizable phase decomposition.
For example, `manuscript:lit-review`'s multi-phase mode delegates strand orchestration (one strand per literature-review theme, each with its own sub-issue, worktree, and collection folder) to `project:epic-dev`:

![Strand fan-out: one epic issue decomposed into four strand sub-issues, each with its own collection folder and acceptance criteria](../assets/diagrams/strand-fanout.svg)

`workflow-reference` documents the branch, state-file, worktree, and GitHub command conventions this pattern relies on.
Before an epic or PR workflow, the skills run the read-only `project-preflight` script (see [Helper scripts](#helper-scripts)) to detect the repository, branch, GitHub command-line interface (CLI) status, and native-agent support.

## Manager loops

For a plan of many steps that should run for hours or days without supervision, `manager-loop` splits the work by capability.
A lead-tier model (Claude Opus at `xhigh`; on Codex, Sol; on Antigravity, Neon) writes the plan pack: one self-contained card per step with a literal acceptance gate, the slot and collision rules or named waves, and the checkpoints.
A mechanical manager on the manager tier (Opus, Sol, or Neon at `medium`) runs the plan tick by tick: it dispatches cards, verifies each step by observing the PR, the diff, and the gate output rather than trusting a report, runs reviews, merges within its authority, and asks the owner only through structured questions.
Judgment goes up a ladder: the lead for design, an advisor on the lead tier for stuck steps, the frontier tier (Fable, Astra, or Carbon) only when the owner asks or the approved plan lists a trigger, and the owner for decisions only the owner can make.

The owner keeps a live parity table that maps capability tiers to models on each platform, and the slots that say how many workers each platform may run and what it can do (browser, graphical user interface (GUI), graphics processing unit (GPU)).
The board template ships defaults for both, plus budget limits, and the owner's approval of the plan accepts them.
Cards name a tier, not a model, so the manager can place work wherever there is capacity.

The board is `board.md`, a Markdown file that is the single source of truth, with `board-log.md` beside it for decisions and the log.
The manager writes it only through `manager_board.py`, which validates the board, computes the dispatch plan, checks each card before dispatch, holds a single-manager lease, enforces the budget limits, and serves a live localhost kanban page that records the owner's answers; the page refuses requests with a foreign `Host` header and guards answers with a per-run token.
Host-specific mechanics (how each host wakes the manager and asks questions) are in [Manager loops across hosts](../cross-agent-compatibility.md#manager-loops-across-hosts).

## Skills

The [project reference](../reference/project.md) lists every skill, agent, command, and helper script in this plugin with the platforms each runs on.

Setup and configuration:

- [**init-project**](../reference/project.md#skill-init-project): scaffolds a new project with `AGENTS.md`, a Claude Code `CLAUDE.md` import wrapper, `.rules/`, `.context/`, `.memory/`, and config files.
- [**update-rules**](../reference/project.md#skill-update-rules): syncs an existing project's instructions, rules, and memory scaffolding with the latest templates without overwriting customizations; a former template rule is reported as `RULE_RETIRED` (for example `serena_mcp.md`, replaced by `lsp.md`) and deleted only on approval.
- [**install-user-instructions**](../reference/project.md#skill-install-user-instructions): installs shared personal defaults at the user level of Claude Code, Codex, Copilot CLI, Cursor, and Antigravity.
- [**project-preflight**](../reference/project.md#skill-project-preflight): read-only startup detection of the repository, shell, terminal, GitHub, and native-agent surfaces.

Engineering workflows:

- [**codebase-onboarding**](../reference/project.md#skill-codebase-onboarding): a verified map of an unfamiliar codebase or research field before planning or editing.
- [**implementation-planning**](../reference/project.md#skill-implementation-planning): lead-tier design and worker-executable phase plans with pre-registered decision gates.
- [**engineering-loop**](../reference/project.md#skill-engineering-loop): one issue, one branch, one reviewed PR.
- [**debugging**](../reference/project.md#skill-debugging): reproduce, isolate, prove, fix, and verify, with gates against shortcut fixes.
- [**epic-dev**](../reference/project.md#skill-epic-dev) and [**workflow-reference**](../reference/project.md#skill-workflow-reference): the epic workflow above and its branch, state-file, and worktree conventions.
- [**manager-loop**](../reference/project.md#skill-manager-loop): hands-off execution of an approved plan, described above.
- [**model-router**](../reference/project.md#skill-model-router): canonical cross-platform model-tier parity table, seat-based routing rules, and same-host versus cross-platform dispatch recipes used by all other skills and plugins (see [Fundamentals](../fundamentals.md#model-tiers-and-effort-levels)).
- [**agent-fanout**](../reference/project.md#skill-agent-fanout): in-session delegation to subagents, briefing rules, supervision, synthesis, and a hard cap of 40 agents per run; defers to `model-router` for parity and dispatch.

Review, CI/CD, and operations:

- [**pr-review-toolkit**](../reference/project.md#skill-pr-review-toolkit): PR review through code, tests, errors, comments, types, and simplify lenses, plus the `seam` lens for integration review; on Codex, `all` and pre-merge reviews use a bounded panel of at most three Sol reviewers at `medium` effort; lens rubrics track Anthropic's upstream `pr-review-toolkit` v1.0.1 (Apache License 2.0).
- [**ci-scaffolding**](../reference/project.md#skill-ci-scaffolding): GitHub Actions workflows for Python (ruff, pytest) and TypeScript (Biome, Bun), and guidance for speeding up slow pipelines.
- [**docker-packaging**](../reference/project.md#skill-docker-packaging): multi-stage Dockerfiles with uv or Bun, health checks, and hardening.
- [**security-audit**](../reference/project.md#skill-security-audit): credential scanning, Open Worldwide Application Security Project (OWASP) checks, and configuration hardening, with a parallel dependency audit.
- [**document-processing**](../reference/project.md#skill-document-processing): Portable Document Format (PDF) and image optical character recognition (OCR), text extraction, and Markdown conversion.

## Agents

- [**pr-review-toolkit**](../reference/project.md#agent-pr-review-toolkit) and [**security-audit**](../reference/project.md#agent-security-audit): fresh-context reviewers that load their skill's `references/`; the `security-audit` skill runs its auditor and `dependency-auditor` in parallel.
- [**dependency-auditor**](../reference/project.md#agent-dependency-auditor): package vulnerability, version, and license scanning.
- [**release-prep**](../reference/project.md#agent-release-prep): pre-release validation.
- [**phase-planner**](../reference/project.md#agent-phase-planner) and [**implementation-worker**](../reference/project.md#agent-implementation-worker): Codex and Copilot templates for the planning and implementation tiers.

Claude Code loads the bundled agents; Codex uses the Tom's Obvious, Minimal Language (TOML) templates in `agents/templates/` after you copy them to `~/.codex/agents/` or `.codex/agents/`; Copilot CLI loads the matching `.agent.md` profiles through its plugin manifest.
On Antigravity (`agy` 1.6.1+), interactive sessions can dispatch same-host workers natively with `invoke_subagent` using exact `Model` display names (`Gemini Helium (High)`, `Gemini Neon (Medium)`), while cross-platform workers and enforced read-only reviews run as headless `agy -p` processes; the native templates in `antigravity/agents/` install with `project-install-agy-agents`.
The reference lists the model each file pins on each platform.

Four skills (`epic-dev`, `install-user-instructions`, `manager-loop`, and `pr-review-toolkit`) also carry an `agents/openai.yaml` file: Codex interface metadata with a display name, a short description, and a default prompt; it defines no agent and sets no model.
For Antigravity, the opt-in `templates/agents/hooks.json` becomes `.agents/hooks.json`, a best-effort guardrail that denies `npm`, `npx`, `pip`, and `uv pip install`, and `project-preflight` reports `HAS_AGY` and `AGY_GIT_WARNING`.

## Commands

The five commands are explicit entry points for workflows that need arguments.
They are slash commands on Claude Code and Copilot CLI; Codex has no commands, so ask in plain words and the matching skill runs; Antigravity converts each command into a skill named `project-cmd-<name>`.

| Command | Arguments | What it does |
| --- | --- | --- |
| [`/init-project`](../reference/project.md#command-init-project) | `<project-description>` | Copies the templates (`AGENTS.md`, `CLAUDE.md`, `.rules/`, `.context/` with its decision records), customizes `AGENTS.md` from the description and the detected language, offers Cursor templates, offers the default GitHub labels once the repository is on GitHub, and verifies the files exist. |
| [`/update-rules`](../reference/project.md#command-update-rules) | `user` or `project` | `project` compares `AGENTS.md`, the `CLAUDE.md` adapter, `.rules/`, and `.memory/` with the templates, presents a numbered update plan, and applies only what you approve; `user` hands over to `install-user-instructions`. With no argument, it asks which level. |
| [`/epic-dev`](../reference/project.md#command-epic-dev) | `<epic description>`, `--resume`, `--next-phase`, or `--finalize` | Starts a new epic from the description, continues the current phase, starts the next pending phase, or skips to the final epic PR and cleanup. |
| [`/epic-status`](../reference/project.md#command-epic-status) | none | Shows the active epic from `.claude/epic.local.md`: branches, a phase checklist with issues and PRs, the epic's worktrees, and GitHub links. |
| [`/release-prep`](../reference/project.md#command-release-prep) | `<version>`, `--patch`, `--minor`, or `--major` | Detects the current version, runs the tests, checks for uncommitted changes and recent CI runs, stops when this release's security or dependency audit report has a Critical finding, bumps and commits the version, and creates the release tag after you confirm. |

## Helper scripts

The plugin's executables live in `scripts/` and are called by absolute path, because plugin helpers are not on `PATH`.
The reference describes each: [`project-preflight`](../reference/project.md#script-project-preflight), [`project-templates-path`](../reference/project.md#script-project-templates-path), [`project-init-templates`](../reference/project.md#script-project-init-templates), [`project-init-labels`](../reference/project.md#script-project-init-labels), [`project-diff-rules`](../reference/project.md#script-project-diff-rules), [`project-bump-version`](../reference/project.md#script-project-bump-version), and [`project-install-agy-agents`](../reference/project.md#script-project-install-agy-agents).
`project-bump-version` bumps plugin, skill, and marketplace versions together and regenerates `docs/reference/`, but does not touch `CITATION.cff` or `.zenodo.json`, which a release bump updates by hand.
`project-diff-rules` also checks `.agents/skills.json` and plugin slash commands for Antigravity.
Two skills carry their own scripts: [`manager_board.py`](../reference/project.md#script-manager-board-py) for the manager-loop board and [`install_user_instructions.py`](../reference/project.md#script-install-user-instructions-py).

`project-preflight --format json` is the startup probe every epic and PR workflow runs first.
It reports the repository root, branch and worktree state, shell and terminal, GitHub CLI command, network, authentication, and token status, and native-agent capability, and it keeps optional capability failures separate from repository detection failures.
It is read-only and never spawns agents.

## Try it

```
/init-project "Python package for electrophysiology analysis"
/update-rules project
"Install user instructions for Claude Code, Codex, Copilot, Cursor, and Antigravity"
/epic-dev "build a community dashboard"
/release-prep --minor
"Set up CI for this Python project with ruff and pytest"
"Run the approved plan hands-off with a manager loop and show me the board"
"Process scanned-document.pdf and convert to markdown"
```

## Learn more

The [Agentic Research Course](https://courses.osc.earth/agentic-research/) week 3, "Project Management with AI," covers epics, sprints, and worktrees hands-on.
