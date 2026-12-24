# Changelog

All notable changes to the Research Skills marketplace are documented here.

## [0.19.0] - 2026-12-23

This release adds the `hed-engine` plugin, which runs the Hierarchical Event Descriptors (HED) language server inside Claude Code and Copilot command-line interface (CLI).

### Added

- **HED Engine plugin 0.1.0:** declares `npx -y hed-lsp-server` for `.json` and `.tsv` files, so the HED language server checks the Brain Imaging Data Structure (BIDS) sidecars and events files that an agent edits.
  Diagnostics were seen to reach the agent in Claude Code for `.json` sidecars; `.tsv` files and Copilot CLI are not tested yet.
  It needs Node.js 22 or later, checks on the user's computer with semantic search off, and installs disabled in Claude Code.
  Codex and Antigravity have no language server support in plugins, so the plugin is not in the Codex marketplace and adds nothing in Antigravity.

### Versions

- project 0.17.0, grant 0.6.2, manuscript 0.12.2, opencite 0.3.3, figures 0.14.2, presentation 0.2.5, neuroinformatics 0.4.1, ml-training 0.1.1, hed-engine 0.1.0,
  marketplace and `CITATION.cff` 0.19.0.

## [0.18.0] - 2026-12-21

This release introduces a universal `project:model-router` skill as the single source of truth for cross-platform model-tier parity and dispatch recipes, replaces the discontinued Antigravity Hydrogen family with Helium (`gemini-helium`), and adds native `agy` 1.6.1+ exact-model subagent dispatch and `schedule` self-pacing for interactive Antigravity sessions and manager loops.
It also rolls forward the `gpt-6.3-astra` frontier model update from PR #175.

### Added

- **Project plugin 0.17.0:** new `model-router` skill (`plugins/project/skills/model-router/`) holding the canonical cross-platform parity table across Claude Code, OpenAI Codex, Antigravity (`agy`), and GitHub Copilot CLI, seat- and capability-based routing rules, and shared platform dispatch references (`antigravity-dispatch.md` and `platform-dispatch.md`).
- **Antigravity (`agy` 1.6.1+) native exact-model dispatch:** interactive `agy` sessions and manager loops can dispatch same-host workers natively via `invoke_subagent` using exact `Model` display names (`Gemini Helium (High)`, `Gemini Helium (Medium)`, `Gemini Neon (High)`, `Gemini Neon (Medium)`, `Gemini Neon (XHigh)`, `Gemini Carbon (High)`), verify the pinned model from `transcript.jsonl`, and self-pace ticks with `schedule(DurationSeconds=1800, TimerCondition="any", ...)`.
- `scripts/update_model_ids.py` now handles optional version segments in family regex patterns (so unversioned base ids like `gemini-helium` match and upgrade automatically when a versioned release ships).

### Changed

- **Antigravity Hydrogen retired, replaced by Helium:** `scripts/model_registry.json` replaces `google.families.hydrogen` with `helium` (`gemini-helium`) and adds `gemini-4-hydrogen` to `retired`; the `implement` (`high`) and `simple` (`medium`) tiers across `model-router`, `agent-fanout`, `manager-loop`, user instructions, docs, and tests now route to Helium.
- **Project plugin 0.17.0:** `agent-fanout`, `manager-loop`, `epic-dev`, `implementation-planning`, `workflow-reference`, `codebase-onboarding`, `install-user-instructions`, `pr-review-toolkit`, and `security-audit` defer to `project:model-router` for canonical parity and dispatch mechanics; `antigravity-dispatch.md` moved from `agent-fanout/references/` to `model-router/references/`.
- **Grant 0.6.2, Manuscript 0.12.2, Figures 0.14.2:** updated cross-plugin Antigravity dispatch pointers in `grant-review`, `grant-figure-qa`, `paper-review`, `humanizer`, `lit-review`, and `figure-qa` to reference `project:model-router` and `agy` 1.6.1+ `invoke_subagent` pinning while preserving standalone inline fallbacks and enforced headless `--mode plan` recipes.

### Verification

- `./scripts/validate` passes (584 repository tests, 112 figures tests, 70 `svg-primitives` tests, generated reference `--check`, and `mkdocs build --strict`).
- `scripts/check_version_bump.py --base origin/main`, `scripts/update_model_ids.py` (live `agy models` check), and `typos` all pass.

### Versions

- project 0.17.0, grant 0.6.2, manuscript 0.12.2, opencite 0.3.3, figures 0.14.2, presentation 0.2.5, neuroinformatics 0.4.1, ml-training 0.1.1,
  marketplace and `CITATION.cff` 0.18.0.

## [0.17.1] - 2026-12-10

This release restructures the documentation site and adds a gate that fails when the docs fall behind the code (epic #160, phases #161 through #166).
Every plugin gets a patch bump, because every `SKILL.md` gained a `metadata.summary`;
the figures and neuroinformatics fixes below ride along.

### Added

- A **Start Here** page: a five-minute quickstart with tabs for Claude Code, Codex, Antigravity, and Copilot command-line interface (CLI),
  covering prerequisites, a one-block install of all eight plugins, a list check, a first prompt, update paths, and three first tasks.
- An **Install** page that replaces Getting Started, with all-plugin install loops, list and update commands per agent, and the consolidated requirements,
  and a **Fundamentals** page that replaces Architecture and adds how skills trigger, skills versus commands per platform, a platform comparison, the model tier table, and overviews of the review, epic, and manager loops.
  The old `getting-started` and `architecture` addresses redirect to the new pages.
- **Guides**: six task walkthroughs (write a grant, review a paper, run an epic, make a figure, run a manager loop, convert to Brain Imaging Data Structure (BIDS)),
  each with prerequisites, sample prompts, how to check the result, common problems, and per-platform differences.
- A generated **Reference** section: one page per plugin listing every skill, agent, command, and helper script with its platforms and the model or tier each agent pins,
  written by `scripts/gen_docs_reference.py` from the plugin files.
  Every skill now carries a plain-language `metadata.summary` in its frontmatter, and agent descriptions open with a third-person sentence the reference can quote.
- A **Changelog** page on the site that includes this file.
- **Docs drift gate:** `./scripts/validate` and the Documentation workflow run `gen_docs_reference.py --check`, which fails when the reference pages are stale;
  `tests/test_docs_coverage.py` fails when a plugin lacks its plugin or reference page, a nav entry, a link from its plugin page to its reference, or a home page row, or when a guide is missing from the nav;
  and `mkdocs build --strict` now fails on broken links, missing anchors, absolute links, and pages left out of the nav.
- **Project plugin 0.16.1:** the `pr-review-toolkit` seam review checks that the docs site, guides, generated reference, `AGENTS.md`, and README describe what an epic shipped, with the reference check and strict build passing.

### Changed

- Every plugin page follows one skeleton: what the plugin is for, its workflows, skills and agents linked to their reference entries, plugin-specific sections, Try it, and Learn more.
  The Project, Presentation, and Opencite pages gain Commands, workflow, and search-strategy detail, and the figures plugin map now shows `svg-primitives`.
- `AGENTS.md` keeps only what an agent working in the repository needs: a corrected structure tree, one or two sentences per plugin, and an Invariants section.
  The README is an overview with one install command per agent, the plugin table, and links into the docs site.
- **Project plugin 0.16.1:** `project-bump-version` regenerates `docs/reference/` after a bump, as the model id bot (`scripts/update_model_ids.py --apply`) does after its automated bumps.
  The `epic-dev` skill description now calls it the skill form of the `/epic-dev` command for hosts without plugin commands, rather than a Codex-only workflow.
- The Documentation workflow also runs when a manifest, skill, agent, command, Antigravity template, helper script, or the reference generator changes.
- The Validation workflow installs the DejaVu and Liberation fonts, and `./scripts/validate` now runs the `svg-primitives` end-to-end tests.

### Fixed

- **Figures plugin 0.14.1:** `svg-primitives` finds fonts in nested directories, so text measurement works on Linux distributions that keep fonts under `/usr/share/fonts/truetype/<family>/`,
  and it picks the best-ranked fallback font anywhere in the search path rather than the first match in directory order.
  On macOS the default measurement font is now `Helvetica.ttc` instead of `HelveticaNeue.ttc`, so auto-sized text boxes come out slightly shorter.
- **Figures plugin 0.14.1:** the Noto Sans and Roboto fallbacks (`NotoSans-Regular`, `Roboto-Regular`) now match; before, the `-Regular` suffix kept them from ever being found.
- **Figures plugin 0.14.1:** an orthogonal arrow whose endpoints share the same coordinate on its primary axis (for example, vertically stacked boxes under `orthogonal-h`) is one straight segment instead of an elbow with zero-length segments.
- **Neuroinformatics plugin 0.4.1:** the `bids-validator` agent on every platform tries the validator on `PATH`, then `bunx bids-validator`, then the Python validator.
- Docs accuracy fixes from an audit against the code: the Codex review panel tiers and templates, the project helper scripts, the five figure builder skills, the Opencite capabilities and configuration, the frontier tier, and the Copilot slash commands.

### Verification

- `./scripts/validate` passes: the repository tests, the figures and `svg-primitives` tests, the reference `--check`, and `mkdocs build --strict` with no warnings.
- `scripts/check_version_bump.py --base origin/main` passes, and `typos` is clean.

### Versions

- project 0.16.1, grant 0.6.1, manuscript 0.12.1, opencite 0.3.3, figures 0.14.1, presentation 0.2.5, neuroinformatics 0.4.1, ml-training 0.1.1,
  marketplace and `CITATION.cff` 0.17.1.

## [0.17.0] - 2026-12-09

This release onboards Google Antigravity (the `agy` CLI) as a fourth supported surface
beside Claude Code, Codex, and GitHub Copilot CLI (epic #145),
and makes the epic approval default explicit.
Releases 0.16.5 through 0.16.25 are recorded in the GitHub releases.

### Added

- **Project plugin 0.16.0:** headless `agy -p` dispatch recipes
  (`agent-fanout/references/antigravity-dispatch.md`) that pin an exact Gemini family and effort,
  run reviewers in plan mode with narrow read-only allow-lists and workers with accept-edits and gate allow-lists,
  and treat denied actions and pre-tool hook denials as failed runs.
- Native Antigravity agent templates in `plugins/<plugin>/antigravity/agents/` for all eleven plugin agents,
  and the `project-install-agy-agents` installer that copies them into an agy agents directory.
- Antigravity install, user-instruction, rule, and LSP surfaces:
  `agy plugin install https://github.com/neuromechanist/research-skills`,
  `install-user-instructions` targeting `~/.gemini/GEMINI.md`,
  Antigravity coverage in the rules and documentation,
  and Antigravity notes in the `.rules/lsp.md` template.
- Downstream template surfaces from an agy run on a downstream repository:
  an opt-in `.agents/hooks.json` package-manager guardrail template,
  `.agents/skills.json` and plugin slash-command checks in `project-diff-rules`,
  and `HAS_AGY` and `AGY_GIT_WARNING` in `project-preflight`.

### Changed

- The model tier ladder gains an Antigravity column
  (lead Neon `xhigh`, manager Neon `medium`, hard implementation Neon `high`, review Neon `medium`,
  straightforward implementation Hydrogen `high`, brute-force edits Hydrogen `medium`, opt-in frontier Carbon `high`),
  and the mechanical loop manager moves to a separate manager tier at `medium` on every platform.
  The model registry tracks the Gemini families from `agy models` as an optional provider.
- Approving an epic plan (`epic-dev`) or plan pack (`manager-loop`) now also approves phase plans
  and reviewed phase merges into the epic branch;
  the one default ask is before the epic merges into the base branch.
- Every review and QA skill (pr-review-toolkit, security-audit, grant-review, grant-figure-qa,
  paper-review, humanizer, lit-review, figure-qa) gains an Antigravity dispatch bullet.

### Versions

- project 0.16.0, grant 0.6.0, manuscript 0.12.0, figures 0.14.0, neuroinformatics 0.4.0,
  marketplace and `CITATION.cff` 0.17.0.

## [0.16.4] - 2026-09-20

This release consolidates the changes merged after `v0.15.13`, including the
cross-agent runtime work tracked by issues #87, #97, and #98, and the final
cross-agent packaging corrections identified during release review.

### Added

- **Project plugin 0.10.0:** a discoverable `project-preflight` skill and
  read-only probe for the
  repository, worktree, shell, terminal, GitHub CLI, credentials, and native
  agent capability surfaces.
- **Project plugin 0.9.0:** a bounded fresh-context PR review panel with
  explicit risk grouping, reviewer accounting, fallback behavior, and cleanup
  requirements for Codex, Claude Code, and Copilot-compatible workflows.
- **Project plugin 0.9.0:** tracked, agent-agnostic `.memory/` scaffolding,
  initialization and update-rules integration, and documented boundaries
  between memory, analysis, and binding ADRs.
- **Manuscript plugin 0.6.0:** a conservative semantic-line-break wrapper for
  LaTeX, including protected verbatim/comment regions, token-alignment
  validation, optional compilation, and a byte-identical `pdftotext` gate.
- **ML-training plugin 0.1.0:** RunPod provisioning, image, lifecycle,
  monitoring, GPU-selection, job-execution, and independent fleet fan-out
  workflows.
- A shared figures backend, figure bible, theme validation, multi-panel
  composition, OCR-aware QA, JSON verdicts, editor handoff tooling, and an
  explicit Atlas Cloud icon backend.
- Grant readability review guidance and SBIR/STTR writing and review support.

### Changed

- Claude Code, Codex, and GitHub Copilot marketplace and plugin manifests now
  remain synchronized, with portable skill references and tool-specific agent
  shells kept thin.
- Review and delegation guidance now separates design, observation,
  supervision, synthesis, and implementation responsibilities across the
  supported agent surfaces.
- Figure, grant, manuscript, and project documentation and validation contracts
  were updated to match the shipped workflows.
- Project helper scripts now resolve their sibling tools directly, and shared
  instructions use absolute plugin-root paths so Codex and Copilot do not rely
  on a plugin `bin/` directory being injected into `PATH`.

### Fixed

- Hardened figure backend and QA contracts for malformed responses, exit codes,
  OCR-skipped text, finding actions, panel scaling, and duplicate panel
  lettering.
- Removed unsafe raw-LaTeX semantic line-break behavior that could alter escape
  sequences, split verbatim content, or swallow following content after a `%`
  comment.
- Corrected cross-agent skill dispatch and namespacing paths so the same shared
  capability can be discovered without relying on one tool's private layout.

### Verification

- The repository validation gate passed, including the filesystem-backed test
  suite, manifest and skill checks, shell checks, documentation build, and
  strict link validation.
