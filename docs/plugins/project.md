# Project

The `project` plugin is the marketplace's development-lifecycle toolkit: initialization, tracked cross-agent project memory, cross-agent user instructions, tiered model routing, epic/sprint workflow, pull request (PR) review, continuous integration and delivery (CI/CD) scaffolding, and core engineering workflows for onboarding, planning, implementation, debugging, multi-agent orchestration, and hands-off execution of approved plans.

## Epics, phases, and worktrees

Complex, multi-phase features are epics: one epic issue, broken into phase sub-issues, each developed in its own git worktree so phases can run in parallel without stepping on each other's working tree.

![Epic branching: main branches to an epic branch, which branches into phases P1 through P6, which integrate back into the epic branch before merging to main](../assets/diagrams/epic-branching.svg)

Each phase gets its own worktree, checked out from the epic branch, so you can have several phases in progress on disk at once:

![Worktree layout: main, epic-hbn, and per-phase feature worktrees (feature/epic-hbn-phase1, feature/epic-hbn-phase2) checked out side by side](../assets/diagrams/worktree.svg)

The same epic → sub-issue → worktree shape generalizes beyond code changes.
`epic-dev` is the entry point other skills delegate to when they need git-tracked, parallelizable phase decomposition.
For example, `manuscript:lit-review`'s multi-phase mode delegates strand orchestration (one strand per literature-review theme, each with its own sub-issue, worktree, and collection folder) to `project:epic-dev`:

![Strand fan-out: one epic issue decomposed into four strand sub-issues, each with its own collection folder and acceptance criteria](../assets/diagrams/strand-fanout.svg)

`workflow-reference` documents the branch, state-file, worktree, and GitHub command conventions this pattern relies on.

Before an epic or PR workflow, invoke the bundled
`<project-plugin-root>/scripts/project-preflight --format json` executable by absolute path;
plugin helpers are not on `PATH`.
`<project-plugin-root>` is the plugin directory that holds `skills/`, `scripts/`, and `templates/`.
It reports the actual repository root, branch/worktree state, shell and terminal, GitHub command-line interface (CLI) command/network/auth/token status, child-shell credential inheritance, and native-agent capability.
It is read-only, never spawns agents, and keeps optional capability failures separate from repository detection failures.

## Manager loops

For a plan of many steps that should run for hours or days without supervision, `manager-loop` splits the work by capability.
A lead-tier model (Claude Opus at `xhigh`; on Codex, Sol; on Antigravity, Neon) writes the plan pack: one self-contained card per step with a literal acceptance gate, the slot and collision rules or named waves, and the checkpoints.
The frontier tier (Fable; on Codex, Astra; on Antigravity, Carbon) is used only when the owner asks, for long-horizon planning the owner names, or when the approved plan lists a frontier trigger.
A mechanical manager on the manager tier, below the lead (Claude Opus at `medium`; Codex Sol at `medium`; Antigravity Neon at `medium`), runs the plan tick by tick: it dispatches cards, verifies each step by observing the PR, the diff, and the gate output rather than trusting a report, runs reviews, merges within its authority, and asks the owner only through structured questions.
Judgment goes up a ladder: the lead for design, an advisor on the lead tier for stuck steps, the frontier tier only on request or by a plan-listed trigger, and the owner for decisions only the owner can make.

The owner keeps a live parity table that maps capability tiers to models on each platform (Claude, Codex, Copilot, or any product added later), and the slots that say how many workers each platform may run and what it can do (browser, graphical user interface (GUI), graphics processing unit (GPU)).
The board template ships defaults for both, plus budget limits, and the owner's approval of the plan accepts them; the manager asks only when something does not match, such as a refused model id or a quota near its end.
Cards name a tier, not a model, so the manager can place work wherever there is capacity, and the owner can move budget between platforms by editing one row.

The board is `board.md`, a Markdown file that is the single source of truth, with `board-log.md` beside it for decisions and the log.
The manager writes it only through `scripts/manager_board.py`, a standard-library Python helper that the skill calls by absolute path.
The helper validates the board, computes the dispatch plan, checks that each card is complete before it is dispatched, holds a single-manager lease, enforces the owner's budget limits, and serves a live localhost kanban that refuses requests with a foreign `Host` header and guards answers with a per-run token.
Every owner question is recorded on the board first, then asked with the host's structured question tool when the host offers one; the owner can answer in the session or on the live board page.
Host-specific mechanics (how each host wakes the manager and asks questions) are in [Manager loops across hosts](../cross-agent-compatibility.md#manager-loops-across-hosts).

## Skills

The [project reference](../reference/project.md) lists every skill, agent, command, and helper script in this plugin with the platforms each runs on.

- **init-project**: scaffold new projects with `AGENTS.md`, a Claude Code `CLAUDE.md` import wrapper, `.rules/`, `.context/`, `.memory/`, and config files.
  `.memory/` contains one Markdown observation per file plus an index; reruns add only missing convention files.
- **project-preflight**: read-only startup detection of repository, shell, terminal, GitHub, and native-agent surfaces with `KEY=VALUE` or JavaScript Object Notation (JSON) output
- **update-rules**: non-destructive project sync of `AGENTS.md`, the `CLAUDE.md` adapter, `.rules/`, and `.memory/` convention files; reports a former template rule as `RULE_RETIRED` (for example the Serena `serena_mcp.md`, replaced by the language-server rule `lsp.md`) and deletes it only on approval; user-level setup delegates to `install-user-instructions`
- **install-user-instructions**: ask which of Claude Code, Codex, Copilot CLI, Cursor, and Antigravity to configure, then preview and install shared personal defaults at each documented user surface without copying them into downstream repositories
- **epic-dev**: the multi-phase feature workflow described above: git worktrees, GitHub issues, and phased PR delivery; by default, approving the epic plan also approves each phase plan and each reviewed phase merge, and the only ask is before the epic merges into the base branch
- **workflow-reference**: branch, state-file, worktree, and GitHub command reference for epic/sprint workflows
- **pr-review-toolkit**: PR and recent-change review across code quality, tests, error handling, comments/docs, type design, and simplification, plus a `seam` lens that runs one integration-scoped reviewer before an epic branch merges or `dev` is promoted to `main` (goal-to-evidence traceability, cross-PR seams, changelog and version truth, unresolved per-PR follow-ups, and a ready / ready-with-fixes / not-ready verdict); lens rubrics track Anthropic's upstream `pr-review-toolkit` v1.0.1 (Apache License 2.0); Codex `all`/pre-merge reviews use a bounded panel of at most three Sol (`gpt-6.2-sol`) reviewers at `medium` effort when preflight detects native subagents, with single/inline fallback and explicit accounting
- **codebase-onboarding**: verified reconnaissance of an unfamiliar codebase or research field before planning or editing: a fixed bootstrap sequence, parallel read-only explorer fan-out, and a report contract separating verified facts from assumptions
- **implementation-planning**: lead-tier macro design followed by worker-executable phase plans, with two registers by stakes, pre-registered decision gates, load-bearing-claim verification, and a mandatory open-judgment-calls list
- **engineering-loop**: the single-PR change workflow: mirror an existing pattern, pin tests first for refactors, per-commit gates against a measured baseline, review with all findings addressed or rejected with reasons
- **manager-loop**: hands-off execution of an approved plan by a manager agent, described above
- **debugging**: reproduce-isolate-prove-fix-verify with anti-shortcut gates (never weaken tests or guardrails, no silent fallbacks)
- **agent-fanout**: orchestrating subagents and teammates within a session with explicit model tiers: Claude Opus lead and driver at `xhigh` (Fable only on request or for long-horizon planning), Opus `high` for hard work, Opus `medium` for implementation and review, Haiku `max` for simple edits; Codex Sol lead and driver at `xhigh` (Astra only on request or for long-horizon planning), Sol `high` for hard work, Terra `high` for implementation, Sol `medium` for review, Luna `max` for simple edits; Antigravity Neon lead and driver at `xhigh` (Carbon `high` only on request), Neon `high` for hard work, Hydrogen `high` for implementation, Neon `medium` for review, Hydrogen `medium` for simple edits; the loop manager runs on Opus, Sol, or Neon at `medium`.
  It adds full-lifecycle briefs, mechanical gates, lead verification, mandatory cleanup of completed one-off agents, and a hard cap of 40 agents per run.
  This is in-session delegation, distinct from the git-tracked epic/worktree workflow above.
- **ci-scaffolding**: generate GitHub Actions workflows for Python (ruff + pytest) or TypeScript (biome + bun test); `references/ci-speed.md` covers measuring and speeding up a slow pipeline (time-balanced sharding behind gate jobs, setup fixes, parallel jobs)
- **docker-packaging**: multi-stage Dockerfiles with uv/bun, health checks, and security hardening
- **security-audit**: credential scanning, dependency audit, Open Worldwide Application Security Project (OWASP) checklist, configuration hardening
- **document-processing**: Portable Document Format (PDF) and image optical character recognition (OCR), text extraction, markdown conversion

## Agents

The plugin ships four agents: **dependency-auditor** (package vulnerability, version, and license scanning), **release-prep** (pre-release validation), and Claude-bundled **pr-review-toolkit** and **security-audit** reviewers; the `security-audit` skill runs its auditor and `dependency-auditor` in parallel.
Codex does not load plugin agents, so the plugin ships four opt-in Tom's Obvious, Minimal Language (TOML) templates in `agents/templates/` to copy into `~/.codex/agents/` or `.codex/agents/`: `pr-review-toolkit` and `security-audit` (reviewers that load their skill's `references/`), `phase-planner` (Sol, `gpt-6.2-sol`, at `xhigh`), and `implementation-worker` (Terra, `gpt-6.1-terra`, at `high`).
Copilot exposes the matching `.agent.md` profiles through its native plugin manifest.
Four skills (`epic-dev`, `install-user-instructions`, `manager-loop`, and `pr-review-toolkit`) also carry an `agents/openai.yaml` file: Codex interface metadata with a display name, a short description, and a default prompt for the skill; it defines no agent and sets no model.
On Antigravity, reviewers and workers run as headless `agy -p` processes through `agent-fanout/references/antigravity-dispatch.md`, and native templates for the four agents in `antigravity/agents/` install with `scripts/project-install-agy-agents`.
The opt-in `templates/agents/hooks.json` becomes `.agents/hooks.json`, a best-effort guardrail that denies `npm`, `npx`, `pip`, and `uv pip install`; `project-diff-rules` checks `.agents/skills.json` and plugin slash commands, and `project-preflight` reports `HAS_AGY` and `AGY_GIT_WARNING`.

## Helper scripts

The plugin's executables live in `scripts/` and are called by absolute path, because plugin helpers are not on `PATH`:

- **project-preflight**: read-only startup probe of the repository, shell, terminal, GitHub, and native-agent surfaces; prints `KEY=VALUE` lines, or JSON with `--format json`
- **project-templates-path**: prints the absolute path of the plugin's `templates/` directory
- **project-init-templates**: copies the project initialization templates into a target directory
- **project-init-labels**: installs a default GitHub label set on the current repository, updating existing labels in place
- **project-diff-rules**: compares an existing `AGENTS.md`, `.rules/`, and configuration (or the user-level file) against the plugin templates and prints `KEY=VALUE` results for `update-rules`
- **project-bump-version**: bumps plugin, skill, and marketplace versions together across every manifest; it does not touch `CITATION.cff` or `.zenodo.json`, which a release bump updates by hand
- **project-install-agy-agents**: installs the marketplace's native Antigravity agent templates where `agy` discovers custom agents (user or project scope)

## Try it

Slash commands such as `/init-project`, `/update-rules`, `/epic-dev`, and `/release-prep` exist on Claude Code and Copilot CLI.
Codex gets the skills only, so ask for the same workflow in plain language;
on Antigravity each command is a skill named `project-cmd-<name>`, such as `project-cmd-epic-dev`.

```
/init-project "Python EEG analysis package"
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
