# Research Skills Marketplace

## Purpose
Cross-agent marketplace providing plugins and skills for academic research workflows and development tooling: literature search and review, grant writing and review, manuscript preparation, figures, presentations, project lifecycle management, neuroinformatics, and cloud GPU provisioning for model training.
The user-facing documentation site lives in `docs/` and is published at https://neuromechanist.github.io/research-skills/;
this file keeps only what an agent working in this repository needs.

## Skills-first model
This marketplace follows a skills-first surface. Skills auto-trigger from natural-language intent (description matching). Commands are kept only for workflows that need explicit `/command args` orchestration: project init, epic/sprint management, version bumps. Thin command wrappers around skills have been removed; do not reintroduce them.

## Marketplace Structure
```
research-skills/
├── .claude-plugin/marketplace.json  # Claude Code marketplace manifest; legacy-compatible for Codex/Copilot
├── .agents/plugins/marketplace.json # Native Codex repo marketplace manifest
├── .github/
│   ├── plugin/marketplace.json      # Native Copilot CLI marketplace manifest
│   └── workflows/                   # tests, typos, docs, release, model-ids
├── plugins/
│   ├── project/                      # Project lifecycle toolkit
│   │   ├── .claude-plugin/plugin.json
│   │   ├── .codex-plugin/plugin.json
│   │   ├── .github/plugin/plugin.json
│   │   ├── commands/{init-project,update-rules,epic-dev,epic-status,release-prep}.md
│   │   ├── skills/{init-project,project-preflight,update-rules,install-user-instructions,workflow-reference,epic-dev,pr-review-toolkit,codebase-onboarding,implementation-planning,engineering-loop,manager-loop,debugging,model-router,agent-fanout,ci-scaffolding,docker-packaging,security-audit,document-processing}/
│   │   ├── agents/{dependency-auditor,release-prep,pr-review-toolkit,security-audit}.md
│   │   ├── agents/templates/{pr-review-toolkit,security-audit,phase-planner,implementation-worker}.{toml,agent.md}
│   │   ├── antigravity/agents/      # native Antigravity agent templates
│   │   ├── templates/               # AGENTS, Claude, Cursor, context, memory, config, CI/CD, agy hooks
│   │   └── scripts/                 # project-preflight, project-init-templates, project-init-labels, project-diff-rules, project-templates-path, project-bump-version, project-install-agy-agents
│   ├── grant/                        # Grant proposal toolkit
│   │   ├── .claude-plugin/plugin.json
│   │   ├── .codex-plugin/plugin.json
│   │   ├── .github/plugin/plugin.json
│   │   ├── skills/{grant-writing,grant-review,grant-figure-qa}/
│   │   ├── agents/{grant-figure-qa,grant-review}.md
│   │   ├── agents/templates/{grant-review,grant-figure-qa}.{toml,agent.md}
│   │   └── antigravity/agents/{grant-review,grant-figure-qa}.md
│   ├── manuscript/                   # Academic manuscript toolkit
│   │   ├── .claude-plugin/plugin.json
│   │   ├── .codex-plugin/plugin.json
│   │   ├── .github/plugin/plugin.json
│   │   ├── skills/{paper-review,manuscript-writing,manuscript-formatting,lit-review,humanizer}/
│   │   ├── agents/{paper-review,humanizer,lit-strand-collector}.md
│   │   ├── agents/templates/{paper-review,humanizer,lit-strand-collector}.{toml,agent.md}
│   │   └── antigravity/agents/{paper-review,humanizer,lit-strand-collector}.md
│   ├── opencite/                     # Literature search and citation management
│   │   ├── .claude-plugin/plugin.json
│   │   ├── .codex-plugin/plugin.json
│   │   ├── .github/plugin/plugin.json
│   │   └── skills/opencite/
│   ├── figures/                      # Publication-quality figures
│   │   ├── .claude-plugin/plugin.json
│   │   ├── .codex-plugin/plugin.json
│   │   ├── .github/plugin/plugin.json
│   │   ├── skills/{figure-bible,scientific-figure,transparent-icons,svg-figure,svg-primitives,ai-full-figure,plot-styling,figure-qa}/
│   │   ├── lib/{image_backend,prompting,theme}.py + schemas/theme.schema.json + tests/
│   │   ├── agents/figure-qa.md + figure-qa-scripts/{check_svg,check_raster,check_plot_script}.py
│   │   ├── agents/templates/figure-qa.{toml,agent.md}
│   │   └── antigravity/agents/figure-qa.md
│   ├── presentation/                 # Interactive slide decks
│   │   ├── .claude-plugin/plugin.json
│   │   ├── .codex-plugin/plugin.json
│   │   ├── .github/plugin/plugin.json
│   │   └── skills/presentation-builder/
│   ├── neuroinformatics/             # Neuro data standards + experiments
│   │   ├── .claude-plugin/plugin.json
│   │   ├── .codex-plugin/plugin.json
│   │   ├── .github/plugin/plugin.json
│   │   ├── skills/{bids-conversion,experiment-design,hed-annotation}/
│   │   ├── agents/bids-validator.md + agents/templates/bids-validator.{toml,agent.md}
│   │   └── antigravity/agents/bids-validator.md
│   ├── ml-training/                  # Cloud GPU provisioning for training/benchmarks
│   │   ├── .claude-plugin/plugin.json
│   │   ├── .codex-plugin/plugin.json
│   │   ├── .github/plugin/plugin.json
│   │   └── skills/runpod/ + references/ + templates/
│   └── hed-engine/                   # HED language server declaration (Claude Code, Copilot CLI)
│       ├── .claude-plugin/plugin.json
│       ├── .github/plugin/plugin.json
│       └── README.md
├── docs/                             # MkDocs site source (published to GitHub Pages)
│   ├── start-here.md, install.md, fundamentals.md, cross-agent-compatibility.md, contributing.md, changelog.md, index.md
│   ├── plugins/                      # one hand-written page per plugin
│   ├── guides/                       # task walkthroughs; nav entries are manual
│   ├── reference/                    # generated by scripts/gen_docs_reference.py; never hand-edit
│   ├── assets/diagrams/              # flat folder of diagrams
│   └── stylesheets/                  # extra CSS (mkdocs.yml extra_css)
├── scripts/
│   ├── validate                      # the contributor and CI validation gate
│   ├── check_version_bump.py         # version-bump check run by CI
│   ├── gen_docs_reference.py         # writes docs/reference/
│   ├── update_model_ids.py           # model id updater
│   └── model_registry.json           # current and retired model ids
├── tests/                            # repository test suite (manifests, skills, installers, routing, docs wording)
├── mkdocs.yml                        # docs site config; nav entries are manual
├── pyproject.toml                    # uv project with the docs dependency group
├── .typos.toml                       # typos spell-check config
├── CHANGELOG.md                      # release history, also the docs Changelog page
├── CITATION.cff, .zenodo.json        # citation metadata; CITATION.cff carries the marketplace version
├── .rules/                           # detailed project rules
├── .context/                         # non-binding analysis (plan.md and design notes)
└── .memory/                          # tracked cross-agent observations
    ├── README.md
    └── INDEX.md
```

## Plugins
Each plugin's canonical description is its docs page; keep these entries to one or two sentences.

- **project** (v0.17.0): Project lifecycle toolkit: startup preflight, initialization, rule and user-instruction updates, epic/sprint workflow, PR review, onboarding, planning, engineering, manager, and debugging loops, model routing, agent fan-out, CI/CD scaffolding, Docker packaging, security audit, and document processing.
  Commands: `/init-project`, `/update-rules`, `/epic-dev`, `/epic-status`, `/release-prep`. See `docs/plugins/project.md`.
- **grant** (v0.6.2): NIH/NSF grant proposal writing, merit and non-scoring readability review, and figure quality assurance.
  See `docs/plugins/grant.md`.
- **manuscript** (v0.12.2): Literature review (multi-phase corpus protocol and single-pass synthesis), peer review, writing guidance, journal formatting, Word/DOCX templates, and the `humanizer` natural-writing pass.
  See `docs/plugins/manuscript.md`.
- **opencite** (v0.3.3): Academic literature search, citation management, PDF retrieval, identifier conversion, and BibTeX export.
  Skills only; see `docs/plugins/opencite.md`.
- **figures** (v0.14.2): Bible-first, AI-capable figure toolkit: a per-project `figures/theme.json`, gpt-image-2 figures and icons through the Codex CLI, SVG and plot tooling, composition at journal width, and figure QA with a JSON verdict that drives a bounded fix loop.
  See `docs/plugins/figures.md`.
- **presentation** (v0.2.5): Interactive Reveal.js presentations from JSON via the Agentic Presentation Builder.
  Skills only; see `docs/plugins/presentation.md`.
- **neuroinformatics** (v0.4.1): Neuroscience data standards (BIDS, HED), experiment design (PsychoPy, LSL), and dataset validation.
  See `docs/plugins/neuroinformatics.md`.
- **ml-training** (v0.1.1): Cloud GPU provisioning for training, distillation, benchmark grids, and short-lived serving through a prebaked-image RunPod workflow.
  Skills only; see `docs/plugins/ml-training.md`.
- **hed-engine** (v0.1.0): HED language server declaration (`npx -y hed-lsp-server`) for Claude Code, disabled by default, and Copilot CLI.
  No skills, and no Codex manifest because Codex plugins have no language server support; keep the two `lspServers` declarations in step (`tests/test_hed_engine_lsp.py`). See `docs/plugins/hed-engine.md`.

## Invariants
- **Helper executables** live inside the plugin, in `plugins/<plugin>/scripts/`, a skill's own `scripts/`, or an agent's scripts folder such as `plugins/figures/agents/figure-qa-scripts/`, and are called by absolute path, never from `PATH` or a top-level `bin/`.
  Never add a top-level `bin/` directory to a plugin: claude.ai chat and Cowork refuse to install any plugin that has one.
- **Review-subagent pattern:** every review and QA surface (`pr-review-toolkit`, `security-audit`, `grant-review`, `grant-figure-qa`, `paper-review`, `humanizer`, `figure-qa`) is a thin dispatch skill over a fresh-context agent, and `lit-review` dispatches its `lit-strand-collector` agents the same way.
  Each agent ships as a Claude-bundled agent in `agents/*.md`, a Codex template and a Copilot `.agent.md` template in `agents/templates/`, and a native Antigravity template in `antigravity/agents/` (native `invoke_subagent` exact-model dispatch and headless `agy -p` dispatch through `model-router/references/antigravity-dispatch.md`); the skill falls back inline to the same `references/` procedure; keep all of them in step.
- **Model routing:** `plugins/project/skills/model-router/SKILL.md` holds the canonical parity table, seat-based routing rules, and dispatch recipes (`agent-fanout/SKILL.md` mirrors the table for fan-out; `docs/cross-agent-compatibility.md` explains it).
  In short: lead roles and the session driver on Opus, Sol, or Neon at `xhigh`; the loop manager and PR review on Opus, Sol, or Neon at `medium`; hard implementation on Opus, Sol, or Neon at `high`; straightforward implementation on Opus `medium`, Terra `high`, or Helium `high`; brute-force edits on Haiku or Luna at `max`, or Helium at `medium`; the frontier tier (Fable, Astra, Carbon) only on request; Sonnet is retired from Claude routing and Hydrogen is retired from Antigravity routing.
  Close completed one-off agents after their reports are incorporated.
- **PR review** is capped at two rounds (full, then fix commits only when substantial), with fixes committed on the PR branch (`pr-review-toolkit/references/review-convergence.md`).
  Every wait has a limit and a next action (`engineering-loop/references/unblock-rules.md`).
- **Epic approval default:** approving an epic plan (`epic-dev`) or plan pack (`manager-loop`) also approves phase plans and reviewed phase merges into the epic branch; the one ask is before the epic merges into the base branch.
- **CI templates:** the project CI templates in `plugins/project/templates/github/workflows/` (and the workflow snippets in the `ci_cd` rule templates) pin action releases that run on Node 24, such as `actions/checkout@v7` and `astral-sh/setup-uv@v10.3.2` (#137); keep Node 24 releases when bumping actions.
- **GitHub text:** text posted to GitHub (issue and PR bodies, comments, reviews, and discussions) keeps each paragraph on one source line; semantic line breaks remain the default elsewhere.
- **Generated reference:** `docs/reference/` is written by `uv run --with pyyaml python scripts/gen_docs_reference.py`; never edit it by hand, and regenerate and commit it after changing any skill, agent, command, helper script, or manifest (`./scripts/validate` runs it with `--check`).
  Give every new skill a `metadata.summary` in its `SKILL.md` frontmatter; the rules are in `docs/contributing.md`.
- **Plugin docs pages:** a new plugin gets `docs/plugins/<name>.md` (skeleton in `docs/contributing.md`), its generated `docs/reference/<name>.md`, and manual entries in both the `Plugins` and `Reference` lists of `mkdocs.yml` `nav`.

## Development
- Detailed project rules live in `.rules/`; check the relevant rule file before
  changing manifests, skills, agents, tests, CI, or language tooling.
- Use Bun for any JS/TS work. See `.rules/javascript.md`.
- Use UV for any Python work (svgutils composition, icon generation, figure QA).
  See `.rules/python.md`.
- Run `./scripts/validate` before opening a PR; it is the same gate CI runs, which adds `scripts/check_version_bump.py --base origin/main` and the `typos` check.
- Each plugin has independent versioning in its own plugin.json
- No mocks in tests. See `.rules/testing.md`.
- No emojis in commits or code. See `.rules/git.md`.

## Project Memory

This repository tracks durable, cross-agent operational observations in
`.memory/`. Read `.memory/INDEX.md` before repeating project work, and write one
fact per Markdown file with frontmatter for its name, type, recording date, and
revalidation date. `.context/decisions/` remains the binding ADR store;
`.context/` remains the non-binding analysis store; `.memory/` is non-binding
observation only. Never commit secrets, tokens, credentials, private
transcripts, customer or personal data, or information about a named
individual. Correct or delete entries when they become false.

## Releases & Citation
The full versioning and changelog rules are in `docs/contributing.md`.

- The marketplace version lives in `.claude-plugin/marketplace.json` and `.github/plugin/marketplace.json` (the Codex `.agents/plugins/marketplace.json` carries no top-level version).
- CI fails a PR that changes a plugin (outside its `tests/`) without raising that plugin's version and the marketplace version (`scripts/check_version_bump.py --base origin/main`).
  `plugins/project/scripts/project-bump-version` keeps the Claude, Codex, Copilot, and marketplace declarations in step and regenerates `docs/reference/`.
- A plugin version also appears in this file (`**name** (vX.Y.Z)`) and in the README plugin table (`| **name** | X.Y.Z |`).
  `project-bump-version` edits neither, so a manual bump updates both by hand in the same commit; `scripts/update_model_ids.py` rewrites both on its automated bumps.
  `./scripts/validate` fails when either differs from the plugin's `.claude-plugin/plugin.json` version (`tests/test_marketplace_integrity.py`), so keep that form.
- The repository is archived to Zenodo on every GitHub release, minting a versioned DOI under a stable concept DOI. When you bump the marketplace version for a release, also bump `version` (and `date-released`) in `CITATION.cff`. `.zenodo.json` carries no version, because Zenodo takes it from the release tag; keep its descriptive fields (title, description, creators, keywords, license) in step with `CITATION.cff`. Merging that bump to `main` makes `.github/workflows/release.yml` tag `vX.Y.Z` and create the GitHub release automatically; do not tag by hand.
- The PR that merges an epic or `dev` into `main` with a marketplace bump adds a `CHANGELOG.md` entry.
- The concept DOI, added to `CITATION.cff` (`doi:`) and the README badge after the first Zenodo deposit, is stable across versions and does not change.

## Model ids
- `scripts/model_registry.json` holds the current model id for each family (Claude Opus, Sonnet, Haiku, Fable; Codex Astra, Sol, Terra, Luna; Antigravity Neon, Carbon, Helium), a version pattern per family, and the retired ids that tests forbid.
- `.github/workflows/model-ids.yml` runs daily at 12:00 Pacific (and on demand): `scripts/update_model_ids.py --apply` compares the registry with the Anthropic and OpenAI model lists, replaces each outdated id by exact match in the files the registry's `scan` globs cover, patch-bumps every touched plugin plus the marketplace and `CITATION.cff`, runs `./scripts/validate` and the version-bump check, and opens or refreshes one PR from `bot/model-ids`. Because events from the default `GITHUB_TOKEN` start no workflows, the job dispatches the required `validate` and `typos` checks on that branch and enables auto-merge, so the PR merges itself once they pass (branch protection on `main` requires both). A bot merge does not trigger the release workflow; the next maintainer merge releases the accumulated version.
- Setup: both providers authenticate through Workload Identity Federation with GitHub OIDC and no stored keys: the shared `neuromechanist/.github/actions/claude-auth@v1` and `openai-auth@v1` actions export the federation environment, and the updater exchanges the tokens itself (Anthropic `POST /v1/oauth/token`, OpenAI `POST https://auth.openai.com/oauth/token`). The Anthropic rule and the OpenAI mappings admit default-branch `push`, `schedule`, and `workflow_dispatch` runs of `neuromechanist` repositories. A provider without a credential is skipped, and the job then fails after opening any PR so the gap stays visible (`--strict` gives the same failure locally). The `google` provider is the exception: it lists models with `agy models` from a signed-in Antigravity CLI, is marked `optional` in the registry, and is skipped with a note, not a failure, when `agy` is not on `PATH` (CI has no `agy`) or `agy models` fails, times out, or lists nothing, so Gemini ids are checked only on a maintainer machine. Opening PRs also needs either the Actions setting "Allow GitHub Actions to create and approve pull requests" or a `MODEL_BOT_TOKEN` secret; a PR opened with the default token does not trigger the Validation workflow.
- Run it locally with `uv run python scripts/update_model_ids.py` (report only) or `uv run --with pyyaml python scripts/update_model_ids.py --apply` (which also regenerates `docs/reference/`); `--from-file openai=~/.codex/models_cache.json` reads the Codex CLI's model cache instead of the API, and `--from-file google=<file>` reads saved `agy models` text output (effort-suffixed ids reduce to base ids).
- A new Claude id usually changes only the registry, because routing text names families rather than ids; review the routing when a family gains a new generation.

## Cross-agent compatibility
- Keep shared project and marketplace instructions in AGENTS.md; detailed
  cross-agent update rules live in `.rules/cross-agent-compatibility.md`.
- Keep CLAUDE.md as `@AGENTS.md`, followed only by Claude Code-specific additions.
- Any plugin update must check Claude Code, Codex, GitHub Copilot CLI, and
  Antigravity (`agy`) manifests and install surfaces together. Antigravity
  installs by converting the Claude manifests (no native manifest ships), and
  each plugin with agents keeps native Antigravity agent templates in
  `antigravity/agents/`, in step with its Claude `agents/*.md`.
- Prefer shared `skills/*/SKILL.md` directories for portable capabilities; keep
  tool-specific agent shells thin and backed by shared `references/`.
