# Research Skills Marketplace

## Purpose
Cross-agent marketplace providing plugins and skills for academic research workflows and development tooling: literature search and review, grant writing and review, manuscript preparation, figures, presentations, project lifecycle management, neuroinformatics, and cloud GPU provisioning for model training.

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
│   │   ├── skills/{init-project,project-preflight,update-rules,install-user-instructions,workflow-reference,epic-dev,pr-review-toolkit,codebase-onboarding,implementation-planning,engineering-loop,manager-loop,debugging,agent-fanout,ci-scaffolding,docker-packaging,security-audit,document-processing}/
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
│   └── ml-training/                  # Cloud GPU provisioning for training/benchmarks
│       ├── .claude-plugin/plugin.json
│       ├── .codex-plugin/plugin.json
│       ├── .github/plugin/plugin.json
│       └── skills/runpod/ + references/ + templates/
├── docs/                             # MkDocs site source (published to GitHub Pages)
│   ├── start-here.md, install.md, fundamentals.md, cross-agent-compatibility.md, contributing.md, changelog.md, index.md
│   ├── plugins/                      # one hand-written page per plugin
│   ├── reference/                    # generated by scripts/gen_docs_reference.py; never hand-edit
│   └── assets/diagrams/              # flat folder of diagrams
├── scripts/
│   ├── validate                      # the contributor and CI validation gate
│   ├── check_version_bump.py         # version-bump check run by CI
│   ├── gen_docs_reference.py         # writes docs/reference/
│   ├── update_model_ids.py           # model id updater
│   └── model_registry.json           # current and retired model ids
├── tests/                            # repository test suite (manifests, skills, installers, routing, docs wording)
├── mkdocs.yml                        # docs site config; nav entries are manual
├── CHANGELOG.md                      # release history, also the docs Changelog page
├── CITATION.cff, .zenodo.json        # citation metadata, kept in step with the marketplace version
├── .rules/                           # detailed project rules
├── .context/                         # non-binding analysis (plan.md and design notes)
└── .memory/                          # tracked cross-agent observations
    ├── README.md
    └── INDEX.md
```

## Plugins
- **project** (v0.16.0): Project lifecycle toolkit with read-only startup preflight for repository, shell, terminal, GitHub, and native-agent surfaces; bounded native PR review panels; tracked cross-agent `.memory/` scaffolding; initialization, cross-agent user-instruction installation, rule/config updates, epic/sprint workflow, CI/CD scaffolding, Docker packaging, security audit, and document processing. `security-audit` follows the review-subagent pattern: a thin dispatch skill sends the checklist to a read-only fresh-context `security-audit` agent (Opus at `medium`) and package scanning to the mechanical `dependency-auditor` agent in parallel, then merges both by one severity rubric. Commands: `/init-project`, `/update-rules`, `/epic-dev`, `/epic-status`, `/release-prep`. On Antigravity, reviewers and workers run as headless `agy -p` processes through `agent-fanout/references/antigravity-dispatch.md`; native agent templates in `antigravity/agents/` install with `scripts/project-install-agy-agents`; `templates/agents/hooks.json` is an opt-in `.agents/hooks.json` guardrail against `npm`, `npx`, `pip`, and `uv pip install`; `project-diff-rules` checks `.agents/skills.json` and plugin slash commands; and `project-preflight` reports `HAS_AGY` and `AGY_GIT_WARNING`. `install-user-instructions` configures Claude Code, Codex, Copilot CLI, Cursor, and Antigravity (`~/.gemini/GEMINI.md`, within agy's 24,000-byte rule-file cap) at their supported user surfaces without duplicating general rules downstream. Model routing keeps every lead role (initiation, architecture, planning, observation, supervision, and synthesis) on the lead tier, Claude Opus, Codex Sol (`gpt-6.2-sol`), or Antigravity Neon (`gemini-4-neon`) at `xhigh`, and the session driver is that lead; the mechanical loop manager runs below it on the manager tier, Opus, Sol, or Neon at `medium`; the frontier tier, Claude Fable or Codex Astra (`gpt-6.2-astra`) at `high` or `xhigh`, or Antigravity Carbon (`gemini-4-carbon`) at `high`, is opt-in, used only when the user asks or for long-horizon jobs or planning the user names; hard implementation goes to Opus, Sol, or Neon at `high`, straightforward implementation (including computer use) to Opus `medium`, Codex Terra (`gpt-6.1-terra`) `high`, or Antigravity Hydrogen (`gemini-4-hydrogen`) `high`, PR review to Opus, Sol, or Neon at `medium`, and brute-force simple edits to Claude Haiku or Codex Luna (`gpt-6-luna`) at `max`, or Hydrogen at `medium`, all with mechanical gates; Antigravity ids are always the base id plus a separate effort; Sonnet is retired from Claude routing (Opus at `medium` outscores Sonnet at `xhigh` on FrontierCode 1.1 for about half the cost). PR review is capped at two rounds (full, then delta only when substantial) with fixes committed on the PR branch (`pr-review-toolkit/references/review-convergence.md`); `pr-review-toolkit` lens rubrics track Anthropic's upstream plugin (v1.0.1, Apache License 2.0), and its `seam` lens (`references/seam-review.md`) runs one integration-scoped reviewer before an epic branch merges or `dev` is promoted to `main`, checking goal traceability, changelog and version truth, and work that fell between already-reviewed PRs; `engineering-loop/references/unblock-rules.md` gives every wait a limit and a next action; CI templates scope triggers, cancel superseded runs, time out every job, skip CI on post-merge bot bump commits, deploy once per merge from the final commit, and pin Node 24 action releases. Completed one-off agents must be closed/removed after their reports are incorporated. By default, approving an epic plan (`epic-dev`) or plan pack (`manager-loop`) also approves phase plans and reviewed phase merges into the epic branch; the one ask is before the epic merges into the base branch. `manager-loop` runs an approved plan hands-off: a lead-written plan pack, a mechanical manager that ticks (dispatch, verify by observation, review, merge) and never merges a PR without its own `project:pr-review-toolkit` review, which the board records in a `Review` column that the merge gate reads before merging and that `done` requires, an advisor ladder (lead tier first; the frontier tier only when the owner asks or the plan lists a trigger), owner-owned live parity and slots across Claude, Codex, Copilot, and later platforms, structured owner questions recorded on the board first, and `skills/manager-loop/scripts/manager_board.py` for the Markdown board (single source of truth, single-manager lease, budget limits, card checks, and a live localhost kanban that records owner answers). Text posted to GitHub (issue and PR bodies, comments, reviews, and discussions) keeps each paragraph on one source line, while semantic line breaks remain the default elsewhere. The `.rules/lsp.md` template replaces the retired Serena Model Context Protocol (MCP) rule: Claude Code uses Anthropic's official Language Server Protocol (LSP) plugins (`*-lsp` such as `pyright-lsp` and `typescript-lsp`) and asks the user before installing a plugin or server binary; `update-rules` reports an existing `serena_mcp.md` as `RULE_RETIRED` with `lsp.md` as its replacement. Helper executables live in `plugins/project/scripts/` (called by absolute path, never from `PATH`) because claude.ai chat and Cowork refuse to install any plugin with a top-level `bin/` directory.
- **grant** (v0.6.0): NIH/NSF grant proposal writing, merit and non-scoring readability review, and figure quality assurance. The `grant-review` NIH rubric follows the three-factor Simplified Review Framework (NOT-OD-24-010) for RPG mechanisms (Factor 1 Importance and Factor 2 Rigor & Feasibility scored 1-9; Factor 3 Expertise & Resources assessed, not scored); F fellowships (NOT-OD-24-107) and T training grants (NOT-OD-24-129) have their own separately revised frameworks, and K scored criteria are unchanged for 2025, so K/F/T stay out of the RPG three-factor structure. The readability mode follows `references/readability-procedure.md` and runs before merit review without assigning scores. Cross-references `manuscript:humanizer` from grant-writing and grant-review for natural-writing passes; a readability review runs the humanizer agent in audit mode alongside the readability reviewer and merges its AI-writing hits into the non-scoring report. Both review surfaces follow the review-subagent pattern (epic #61): `grant-review` and `grant-figure-qa` are thin dispatch skills with Claude-bundled fresh-context agents, Codex templates, Copilot plugin-agent templates, headless `agy -p` dispatch with native Antigravity templates in `antigravity/agents/`, and inline fallback through the same `references/` procedures when no configured subagent is available.
- **manuscript** (v0.12.0): Literature review (multi-phase citation-traceable corpus protocol + single-pass thematic synthesis), peer review, writing guidance, semantic-line-break-safe journal formatting, polished Word/DOCX reference templates with inline or end-of-document figures, and the `humanizer` skill for a final natural-writing pass (adapted from [blader/humanizer](https://github.com/blader/humanizer), MIT, Siqi Chen; extended with 16 original research- and grant-prose patterns, including hidden actors and unanchored pronouns, and a quick scan). `paper-review` and `humanizer` follow the same pattern: thin dispatch skill, Claude-bundled fresh-context agent (Opus at `medium`), Codex template, Copilot plugin-agent template, headless `agy -p` dispatch with a native Antigravity template in `antigravity/agents/`, and inline fallback through `references/`; the humanizer editor runs in rewrite or audit mode, splits long documents into parallel per-section editors on request, and edits the source in place only when asked. `lit-review` Phase 1 dispatches one `lit-strand-collector` agent (Opus at `medium`) per strand in parallel, each working from its brief alone under `references/strand-collection-procedure.md`, with no invented bibliographic fields and no cross-strand synthesis.
- **opencite** (v0.3.2): Academic literature search, citation management, PDF retrieval, identifier conversion, and BibTeX export. Skills only. (Single-pass literature-review synthesis moved to `manuscript:lit-review`.)
- **figures** (v0.14.0): Bible-first, AI-capable figure toolkit. `figure-bible` scaffolds and validates the per-project `figures/theme.json` (palette, typography, text limits, Codex model settings) that every other figures skill and the QA scripts read; `ai-full-figure` renders single panels or whole multi-panel figures with gpt-image-2 through the Codex CLI (default `gpt-6-luna` at `xhigh` effort; the OpenAI Images API is the fallback when Codex is unusable and a key exists) with large verbatim titles and panel letters, generates panels in parallel with reference-image consistency, composes them at journal width, and follows a text ladder (model text for titles and short labels, SVG overlay for dense labels, plot or vector skills for numerals and equations); `transparent-icons` uses the same shared backend (`plugins/figures/lib/image_backend.py`, with `CODEX_BIN` override and a 10 s hang-detecting preflight) and keeps the model's native alpha; `scientific-figure` (svgutils composition with font validation, which reads a `px` font-size as an SVG user unit, and Inkscape/cairosvg export), `svg-primitives` (mm-precise SVG builder), `svg-figure` (hand-authoring conventions and editor handoff), and `plot-styling` (library decision tree with SciencePlots recipes) are unchanged in role. `figure-qa` follows the review-subagent pattern (`Agent(subagent_type: "figures:figure-qa")`, Codex and Copilot templates, headless `agy -p` dispatch with a native Antigravity template in `antigravity/agents/`, inline fallback); its raster branch now OCRs expected strings and measures their point size, both branches accept `--palette theme.json`, and every report ends with a JSON verdict (`status`, `findings[].action`) that drives the generate, QA, fix loop in `figure-qa/references/iterate-loop.md` (N candidates in parallel, QA in one parallel Opus `medium` dispatch, one targeted change per iteration, three iterations max).
- **presentation** (v0.2.4): Interactive Reveal.js presentations from JSON via the Agentic Presentation Builder. The skill runs the engine through its `apb` CLI (`bunx`/`npx github:neuromechanist/agentic-presentation-builder#<tag> validate|present|export`, or a managed cache clone for iterative authoring) instead of a hardcoded local path, and ships a `references/course-style.md` house-style guide (incremental bullet animations, code sections, two-column image layouts, callouts, title block) distilled from the Open Science Collective (OSC) Agentic Research Course decks. Skills only.
- **neuroinformatics** (v0.4.0): Neuroscience data standards (BIDS, HED), experiment design (PsychoPy, LSL), and dataset validation. `hed-annotation` validates HED strings and looks up tags, library schemas included, through the public HED engine (`https://hedtools.org/hed-lsp/v1`) with `curl` and nothing to install; it reads the served schemas instead of hard-coding a version, and stops when the network is blocked. Skills plus a Claude-bundled BIDS validator agent, a Codex template, a Copilot plugin-agent template, and a native Antigravity template in `antigravity/agents/`.
- **ml-training** (v0.1.0): Cloud GPU provisioning for training, distillation, benchmark grids, and short-lived serving. The `runpod` skill is the prebaked-image workflow: every install, download, and compile happens once in a locally built container image, so boot-to-verified is 16 s on a warm host and 64 s on a cold host (1.9 GB pull) instead of the 8-10 min a stock image spends on pod-side installs (measured 2026-08-12, RunPod secure cloud). Ships parameterized lifecycle templates (`Dockerfile`, `start.sh`, `pod-up.sh`, `pod-run.sh`, `pod-down.sh`) with stage markers and detached `tmux` runs, plus four references: the 19-entry provisioning pitfall catalog (glibc/base-image mismatch, `ssh` not inheriting Docker `ENV`, no auto-injected key on REST-created pods, `rsync` chown failures, broken host pools, fire-and-forget launches, plus three fleet-orchestration traps: stdin-eating `ssh` in loops, zsh not word-splitting command chains, and `pkill -f` killing its own `ssh` session; and two monitoring traps: Python block-buffering stdout under a pipe, and a zero-match `grep` reading as an unreachable pod), GPU selection (GraphQL stock queries, the non-monotonic pricing ladder, the single-card to multi-node scale ladder), job execution (sync, detach, verify, fetch, terminate), and fan-out (independent single-GPU pods rather than multi-node clusters, duration-based slicing, partial-stock queueing, verify-one-then-replicate, retry-with-backoff launchers, fleet monitoring with ETA calibration, reap-on-completion, and startup anatomy). Skills only.

## Development
- Detailed project rules live in `.rules/`; check the relevant rule file before
  changing manifests, skills, agents, tests, CI, or language tooling.
- Use Bun for any JS/TS work. See `.rules/javascript.md`.
- Use UV for any Python work (svgutils composition, icon generation, figure QA).
  See `.rules/python.md`.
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
- The marketplace version lives in `.claude-plugin/marketplace.json` and `.github/plugin/marketplace.json` (the Codex `.agents/plugins/marketplace.json` carries no top-level version).
- CI fails a PR that changes a plugin (outside its `tests/`) without raising that plugin's version and the marketplace version (`scripts/check_version_bump.py --base origin/main`).
- The repository is archived to Zenodo on every GitHub release, minting a versioned DOI under a stable concept DOI. When you bump the marketplace version for a release, also bump `version` (and `date-released`) in `CITATION.cff` and keep `.zenodo.json` in sync. Merging that bump to `main` makes `.github/workflows/release.yml` tag `vX.Y.Z` and create the GitHub release automatically; do not tag by hand.
- The concept DOI, added to `CITATION.cff` (`doi:`) and the README badge after the first Zenodo deposit, is stable across versions and does not change.

## Model ids
- `scripts/model_registry.json` holds the current model id for each family (Claude Opus, Sonnet, Haiku, Fable; Codex Astra, Sol, Terra, Luna; Antigravity Neon, Carbon, Hydrogen), a version pattern per family, and the retired ids that tests forbid.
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
