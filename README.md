# Research Skills

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.20696515.svg)](https://doi.org/10.5281/zenodo.20696515)

Cross-agent marketplace for academic research workflows and development tooling. Install individual plugins for literature search, grant proposals, manuscript preparation, figures, presentations, project lifecycle management, neuroinformatics, and cloud GPU provisioning for model training.

> [!TIP]
> This marketplace is taught week-by-week in the free [Agentic Research Course](https://courses.osc.earth/agentic-research/) from the Open Science Collective.

## Install

### Claude Code

In Claude Code, type `/plugin`, select **Add marketplace**, enter:

```
neuromechanist/research-skills
```

Then select which plugins to install. Each plugin is independent.

Install all plugins via CLI:

```bash
claude plugin marketplace add neuromechanist/research-skills
for p in project grant manuscript opencite figures presentation neuroinformatics ml-training; do
  claude plugin install "$p@research-skills"
done
```

### Codex

Codex can use the native repo marketplace at `.agents/plugins/marketplace.json`; the Claude-compatible `.claude-plugin/marketplace.json` remains for legacy-compatible installs.

```bash
codex plugin marketplace add neuromechanist/research-skills
codex plugin marketplace add ./path/to/research-skills
```

Each plugin also has a native `.codex-plugin/plugin.json` manifest. Then open `/plugins` in Codex and install the plugins you need.

### GitHub Copilot CLI

Copilot CLI can use the native marketplace at `.github/plugin/marketplace.json`. Each plugin also has a native `.github/plugin/plugin.json` manifest.

```bash
copilot plugin marketplace add neuromechanist/research-skills
copilot plugin marketplace browse research-skills
copilot plugin install project@research-skills
```

### Antigravity

The Antigravity CLI (`agy`) converts the Claude marketplace on install and installs all eight plugins at once; rerun the same command to update.
`agy` cannot register a third-party catalog, so `name@marketplace` installs do not work here.

```bash
agy plugin install https://github.com/neuromechanist/research-skills
```

The converter copies plugin agents, but `agy`'s loader skips them because their Claude frontmatter is not valid `agy` agent frontmatter,
so install the native review and QA agents with the installer (optional):

```bash
~/.gemini/config/plugins/project/scripts/project-install-agy-agents --scope user
```

Rerun `project-install-agy-agents` after `agy plugin install` updates the plugins, so the installed agents match the new templates.

Limits: commands become skills named `project-cmd-<name>` (for example `project-cmd-epic-dev`), and the custom agents cannot pin a model family or effort.
Exact-tier reviews and workers run as headless `agy -p` processes, as described in the project plugin's `agent-fanout/references/antigravity-dispatch.md`.

See [docs/cross-agent-compatibility.md](docs/cross-agent-compatibility.md) for the researched registration paths and source links.

## Plugins

Skills auto-trigger on user intent (described per-plugin below). Slash commands are reserved for workflows that need explicit orchestration entry points.

| Plugin | Version | Description | Skills | Commands |
|--------|---------|-------------|--------|----------|
| **project** | 0.16.0 | Project lifecycle with startup preflight, bounded native PR review panels, tracked cross-agent project memory, init, cross-agent user instructions, tiered model routing, epic workflow, onboarding, planning, engineering loop, manager loop with a live board, debugging, agent fan-out, CI/CD, Docker, security, doc-processing | `init-project`, `project-preflight`, `update-rules`, `install-user-instructions`, `workflow-reference`, `epic-dev`, `pr-review-toolkit`, `codebase-onboarding`, `implementation-planning`, `engineering-loop`, `manager-loop`, `debugging`, `agent-fanout`, `ci-scaffolding`, `docker-packaging`, `security-audit`, `document-processing` | `/init-project`, `/update-rules`, `/epic-dev`, `/epic-status`, `/release-prep` |
| **grant** | 0.6.0 | NIH/NSF and SBIR/STTR grant proposal writing, merit/readability review, and figure QA | `grant-writing`, `grant-review`, `grant-figure-qa` | -- |
| **manuscript** | 0.12.0 | Academic manuscript multi-phase + single-pass lit review, peer review, writing, semantic-line-break-safe journal formatting, Word/DOCX draft templates with inline or end-of-document figures, and a fresh-context humanizer editor agent | `lit-review`, `paper-review`, `manuscript-writing`, `manuscript-formatting`, `humanizer` | -- |
| **opencite** | 0.3.2 | Literature search, citation management, PDF retrieval | `opencite` | -- |
| **figures** | 0.14.0 | Publication-quality figures plugin (eight skills + QA agent; explicit Atlas Cloud icon backend) | `scientific-figure`, `figure-bible`, `transparent-icons`, `svg-figure`, `svg-primitives`, `ai-full-figure`, `plot-styling`, `figure-qa` | -- |
| **presentation** | 0.2.4 | Interactive Reveal.js presentations from JSON | `presentation-builder` | -- |
| **neuroinformatics** | 0.4.0 | BIDS conversion/validation, HED annotation, PsychoPy experiment design | `bids-conversion`, `experiment-design`, `hed-annotation` | -- |
| **ml-training** | 0.1.0 | Cloud GPU provisioning: prebaked images, pod lifecycle scripts, GPU selection, cost control | `runpod` | -- |

## Research Plugins

### opencite

Search academic literature, explore citation graphs, download PDFs, and export BibTeX. Wraps the [`opencite`](https://github.com/neuromechanist/opencite) CLI, aggregating Semantic Scholar, OpenAlex, PubMed, arXiv, and bioRxiv.

```
"Find the top 10 most cited papers on brain-computer interfaces"
"Look up DOI 10.1038/nature12373 and download the PDF"
"Convert this PDF to markdown"
```

### grant

Draft and review NIH and NSF grant proposals with mechanism-specific templates (R01, R21, K99, CAREER, SBIR/STTR, etc.). Small-business support covers milestone-driven aims, the 12-page Commercialization Plan, small-business review criteria, and a curated index of funded NIAID sample applications. `grant-review` supports merit review plus a non-scoring readability pass with anchored, page-neutral rewrites before a panel review. Includes a `grant-figure-qa` skill that checks figures for resolution, accessibility, and NIH/NSF compliance. As of epic #61, `grant-review` and `grant-figure-qa` use thin-dispatch skills with Claude-bundled fresh-context agents, Codex agent templates, Copilot plugin-agent templates, and headless `agy -p` dispatch with native Antigravity templates in `antigravity/agents/`; when those agents are not configured, the skills run the same reference procedure inline. Skills for research strategy guidelines, writing style, budget justification, scoring criteria, and resubmission response.

```
"Write the significance section for an R01 on motor cortex"
"Review my R21 proposal at proposal.pdf as an NIH study section"
"Draft milestone-driven specific aims for an SBIR Phase I"
```

### manuscript

Academic manuscript toolkit covering the full lifecycle: literature review (both multi-phase citation-traceable corpus protocol and single-pass thematic synthesis), writing guidance (IMRAD structure, section templates), peer review (methodology, statistics, reproducibility), and journal-specific formatting (IEEE, Nature, PNAS, Elsevier, LaTeX/BibTeX management) with a guarded semantic-line-break wrapper for SemBr, plus a polished Pandoc reference DOCX with inline or end-of-document figure placement. Includes revision response templates. As of epic #61, `paper-review` is a thin-dispatch skill with a Claude-bundled fresh-context agent, a Codex agent template, a Copilot plugin-agent template, and headless `agy -p` dispatch with a native Antigravity template in `antigravity/agents/`; when those agents are not configured, the skill runs the same reference procedure inline. `humanizer` follows the same pattern: an Opus (`medium`) fresh-context editor removes AI-writing tells in rewrite or audit mode, and the skill falls back to the same procedure inline for short passages or when no agent is available.

The `manuscript:lit-review` skill covers two modes: a rigorous, iterable, citation-traceable multi-phase workflow where every claim in a direction paper links back to a paper-card on disk, plus an express single-pass synthesis pipeline for writing an Introduction or Background section. The multi-phase workflow can delegate phase orchestration (epic issue, sub-issues, worktrees, state file) to `project:epic-dev` for git-tracked reviews.

```
"Review this manuscript at paper.pdf as a peer reviewer"
"Format my paper for Nature Neuroscience"
"Start a multi-phase lit review on EEG-based BCIs with strands tools, data, science"
"Write a single-pass literature review on motor cortex oscillations"
```

### figures

Publication-quality figures plugin (Nature, Science, PNAS, Cell, and other journals). v0.13.0 adds an explicit Atlas Cloud icon backend to the v0.12.0 bible-first AI pipeline: `figure-bible` scaffolds and validates one `figures/theme.json` per project, `ai-full-figure` renders single panels or whole multi-panel figures with gpt-image-2 through the Codex CLI with large verbatim titles and panel letters (text ladder, parallel panels, reference-image consistency, journal-width composition), `transparent-icons` shares the new `lib/image_backend.py` (`CODEX_BIN` override, 10 s hang-detecting preflight, native alpha) while supporting Atlas only when requested, and `figure-qa` OCRs expected strings, checks palettes against the theme, and returns a JSON verdict that drives a bounded generate, QA, fix loop. v0.14.0 adds headless `agy -p` dispatch for `figure-qa` on Antigravity and a native Antigravity template in `antigravity/agents/`. v0.13.2 moves the default Codex model to `gpt-6-luna`. v0.13.1 reads a `px` font-size as an SVG user unit in `validate_fonts.py`, so matplotlib text at the journal minimum no longer fails falsely (issue [#113](https://github.com/neuromechanist/research-skills/issues/113)). v0.10.6 fixes `ai-full-figure` and `svg-primitives` SKILL frontmatter loadability. v0.10.5 adds native Copilot plugin metadata for the QA agent template. v0.10.4 makes `validate_fonts.py` viewBox-aware so it reports the physical point size (a bare font-size in an mm-viewBox is mm, not pt), which lets svg-primitives output pass figure-qa's font check, and completes the svg-figure examples migration to svg-primitives (issue [#52](https://github.com/neuromechanist/research-skills/issues/52)). v0.10.3 implements the `figure-qa` SVG-branch geometry section (text-overflow, arrow-tip-to-target, sibling bbox-overlap; issue [#47](https://github.com/neuromechanist/research-skills/issues/47)). v0.10.2 makes `figure-qa` a cross-agent thin-dispatch skill over the existing QA agent (epic [#61](https://github.com/neuromechanist/research-skills/issues/61)). v0.10.1 closed epics [#31](https://github.com/neuromechanist/research-skills/issues/31) (plugin redesign) and [#48](https://github.com/neuromechanist/research-skills/issues/48) (svg-primitives): seven skills and the unified QA agent.

- `scientific-figure` skill — svgutils-based composer that places panels at exact mm coordinates and preserves text as SVG `<text>` elements so font sizes are inspectable. `validate_fonts.py` walks the transform stack and folds in the root width/viewBox scale to report the physical point size (a bare or `px` font-size in an mm-viewBox is mm, not pt; other explicit units are absolute), flagging anything below the journal minimum (Nature 5 pt, Science/Cell/PNAS 6 pt). `export.py` detects Inkscape on `$PATH` and uses it when present, falling back to cairosvg. End-to-end example: `examples/two-column-figure.py`.
- `figure-bible` skill — step zero: `init_theme.py` scaffolds and `validate_theme.py` validates the per-project `figures/theme.json` (journal profile, palette presets including Okabe-Ito and neuro-flat, typography, text limits, Codex model settings) against `schemas/theme.schema.json`; `lib/theme.py` is the single implementation the generators and QA scripts share.
- `transparent-icons` skill — flat scientific icons (brain, neuron, EEG cap, DNA, etc.) through the shared Codex or OpenAI backend, or explicit Atlas Cloud, styled by the theme, keeping the model's native alpha (`--transparency-method auto` skips local removal when the cutout is clean; Pillow threshold and opt-in `rembg` + BiRefNet remain as fallbacks).
- `svg-figure` skill — hand-authoring conventions for SVG schematics and the SVG-spec reference for `figure-qa`. Reference docs cover element-consistency rules, arrow patterns with proper marker geometry, text alignment with bbox arithmetic, and palette compliance (with near-gray exemption for axis chrome). For new Python-driven schematics, prefer `svg-primitives` instead — `svg-figure`'s SKILL.md leads with that recommendation and each pattern carries a "done automatically by svg-primitives" callout.
- `svg-primitives` skill — mm-precise SVG builder in Python on drawsvg + svgpathtools + fontTools. Auto-fits text boxes from measured font metrics, snaps arrow endpoints to box edges via path intersection, emits `<marker orient='auto'>` for tangent-correct arrowheads on straight/cubic/orthogonal/multi-waypoint paths, and uses named layers for deterministic paint order. In-process validation via `Canvas.save(validate='warn'|'strict'|'off')` and `Canvas.validate()` runs four checks (text-overflow, arrow-tip-distance, marker-orient, sibling-overlap). Ships `LabeledBox`, `Pill`, `Diamond`, `Arrow.connect`, `Bracket`, `Annotation`, `Group`, `Shape` Protocol, and a 68-test E2E suite asserting the invariants on rendered SVGs.
- `ai-full-figure` skill — single panels (`generate_figure.py`, repeatable `--text ROLE:PLACEMENT:STRING`, `--n` candidates, `--ref` conditioning, `--edit` for targeted changes) or whole multi-panel figures (`build_figure.py --spec figure.json`: first panel, then the rest in parallel with the first as reference when `consistency: first-panel` is set, composed at journal width into SVG, PDF, and PNG with a `manifest.json`) rendered by gpt-image-2 through the Codex CLI (default `gpt-6-luna` at `xhigh`). A text ladder keeps model-rendered text to panel letters, titles, and short labels, routes dense labels to the SVG overlay (`overlay_labels.py`, now with correct pt units, `--check`, and `--grid`), and numerals or equations to the plot and vector skills.
- `plot-styling` skill — library decision tree across matplotlib, seaborn, plotnine, plotly, and PyVista, with SciencePlots recipes for Nature, IEEE, Science, Cell, PNAS, and APS journals. End-to-end example `sciplots_panel.py` produces a Nature 1-column panel using `science + nature + bright + no-latex` that passes the `figure-qa` plot-script and SVG branches.
- `figure-qa` skill + agent — a thin dispatch skill (epic #61) that routes to a fresh-context Claude agent when available, with a Codex agent template, a Copilot plugin-agent template, headless `agy -p` dispatch with a native Antigravity template in `antigravity/agents/`, and an inline fallback using the same reference procedure. Type-dispatches across SVG / raster / plot-script / composed-figure inputs. Helper scripts (`check_svg.py`, `check_raster.py`, `check_plot_script.py`) handle programmatic checks (font minima, palette compliance against a preset or the project `theme.json`, SVG-branch geometry [text-overflow, arrow-tip-to-target, sibling bbox-overlap, now counting `<image>` and closed `<path>` shapes], alpha-channel correctness, DPI, OCR of expected strings with measured point size, library recommendations) and emit a JSON verdict with `--json`; `references/iterate-loop.md` defines the bounded generate, QA, fix loop with strict separation from VLM rubric scoring (clarity, hierarchy, alignment, palette coherence, journal-fit). Programmatic checks own anything with ground truth; VLM judgment is reserved for "does this look balanced." Complementary to `svg-primitives`' in-process validators: figure-qa validates arbitrary SVGs (including hand-authored ones); svg-primitives validates SVGs it produced, before they hit disk.

### presentation

Create interactive Reveal.js presentations from JSON using the [Agentic Presentation Builder](https://github.com/neuromechanist/agentic-presentation-builder). Supports 7 element types (text, bullets, images, Mermaid diagrams, callouts, code blocks, tables), 5 themes, animated progressive reveals, speaker notes, and LaTeX math.

The skill teaches Claude the JSON schema and authoring workflow; the builder repo handles rendering.

```
"Create a 10-slide academic presentation on EEG signal processing"
"Build a conference talk on brain-computer interfaces"
```

### neuroinformatics

Neuroscience data standards, experiment design, and dataset validation:

- **BIDS conversion** -- convert EEG, EMG, and other modalities to Brain Imaging Data Structure (BIDS) format with proper file naming, JSON sidecars, and metadata
- **Experiment design** -- scaffold PsychoPy experiments with stimulus presentation, Lab Streaming Layer (LSL) marker integration, and BIDS-compatible output
- **HED annotation** -- validate Hierarchical Event Descriptors (HED) strings and look up schema tags, including SCORE, LANG, and MOUSE library tags, through the public HED engine at `https://hedtools.org/hed-lsp/v1`; nothing to install, network access required
- **BIDS validator agent** -- autonomously validate datasets, diagnose errors, and apply fixes. Claude has the bundled agent shell, Codex has an agent template, Copilot exposes the `.agent.md` template through the native plugin manifest, and Antigravity gets a native Antigravity template in `antigravity/agents/`.

```
"Convert ./raw-data to BIDS format, modality EEG, task rest"
"Validate the BIDS dataset at ./bids-dataset"
"Design a visual oddball ERP paradigm with 2 conditions"
"Validate the HED column of events.tsv"
```

## Development Plugins

### project

Complete project lifecycle toolkit combining initialization, epic/sprint workflow, and CI/CD management:

- **init-project** -- scaffold new projects with AGENTS.md, a Claude Code CLAUDE.md import wrapper, `.rules/`, `.context/`, `.memory/`, and config files
- **project-preflight** -- read-only startup detection of the repository, worktree, shell, terminal, GitHub CLI, credentials, and native-agent surfaces, with `KEY=VALUE` or JSON output from the bundled `scripts/project-preflight`
- **update-rules** -- non-destructive project sync of AGENTS.md, the CLAUDE.md adapter, `.rules/`, and `.memory/` convention files against latest templates; user-level setup delegates to `install-user-instructions`
- **install-user-instructions** -- ask which of Claude Code, Codex, Copilot CLI, Cursor, and Antigravity to configure; preview and install a managed global-default block at each supported user surface without duplicating it in repositories
- **epic-dev** -- Codex-facing entrypoint for the `/epic-dev` multi-phase feature workflow with git worktrees, GitHub issues, and phased PR delivery
- **workflow-reference** -- branch, state-file, worktree, and GitHub command reference for epic/sprint workflows
- **pr-review-toolkit** -- PR and recent-change review across code quality, tests, error handling, comments/docs, type design, and simplification, plus a `seam` lens for integration reviews: before an epic branch merges or `dev` is promoted to `main`, it checks that the epic's goals are met end to end, that changelogs and versions match what landed, and that nothing fell between the already-reviewed PRs. Lens content is adapted from Anthropic's [`pr-review-toolkit`](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/pr-review-toolkit) v1.0.1 (Apache License 2.0) as a cross-agent rewrite with shared rubrics in `references/`.
- **codebase-onboarding** -- verified reconnaissance of an unfamiliar codebase or research field before planning or editing: a fixed bootstrap sequence (inventory, intent docs, code, history, what actually runs, SDK probes), parallel read-only explorer fan-out, and a report contract separating verified facts from assumptions
- **implementation-planning** -- lead-tier macro design followed by worker-executable phase plans: two registers by stakes, pre-registered decision gates, load-bearing-claim verification, and a mandatory open-judgment-calls list
- **engineering-loop** -- the single-PR change workflow: mirror an existing pattern, pin test first for refactors, per-commit gates against a measured baseline, review with all findings addressed or rejected with reasons, plus a detached background-jobs protocol for long-running work
- **manager-loop** -- run an approved plan hands-off: a lead-written plan pack (cards, slots or waves, checkpoints), a mechanical manager on the manager tier (Opus, Sol, or Neon at `medium`) that ticks (dispatch, verify by observation, review, merge), an advisor ladder (lead tier first; the frontier tier only when the owner asks or the plan lists a trigger), owner-owned live parity across Claude, Codex, and Copilot, structured owner questions, and a Markdown board with a live localhost kanban
- **debugging** -- reproduce-isolate-prove-fix-verify with anti-shortcut gates (never weaken tests or guardrails, no silent fallbacks) and a numerical-debugging reference for reference-implementation parity work
- **agent-fanout** -- orchestrating subagents and teammates with explicit cross-agent tiers: Claude Opus lead and driver at `xhigh` (Fable only on request or for long-horizon planning), Opus `high` for hard work, Opus `medium` for implementation and review, Haiku `max` for simple edits; Codex Sol lead and driver at `xhigh` (Astra only on request or for long-horizon planning), Sol `high` for hard work, Terra `high` for implementation, Sol `medium` for review, Luna `max` for simple edits; Antigravity Neon lead and driver at `xhigh` (Carbon `high` only on request), Neon `high` for hard work, Hydrogen `high` for implementation, Neon `medium` for review, Hydrogen `medium` for simple edits; the loop manager on Opus, Sol, or Neon `medium`, below the lead; full-lifecycle briefs, mechanical gates, lead verification, completed-agent cleanup, and a hard cap of 40 agents per run
- **CI scaffolding** -- generate GitHub Actions workflows for Python (ruff + pytest) or TypeScript (biome + bun test)
- **Docker packaging** -- multi-stage Dockerfiles with uv/bun, health checks, and security hardening
- **Security audit** -- credential scanning, dependency audit, OWASP checklist, configuration hardening
- **Document processing** -- PDF/image OCR, text extraction, markdown conversion

Includes autonomous agents: **dependency-auditor** (package vulnerability, version, and license scanning), **release-prep** (pre-release validation), and Claude-bundled **pr-review-toolkit** and **security-audit** reviewers; the `security-audit` skill runs its auditor and `dependency-auditor` in parallel. Codex gets opt-in TOML templates under `plugins/project/agents/templates/` for PR review, security audit, phase planning (Sol, `gpt-6.2-sol`, at `xhigh`), and implementation (Terra, `gpt-6.1-terra`, at `high`); Copilot exposes matching `.agent.md` profiles through the native plugin manifest. On Antigravity, reviewers and workers run as headless `agy -p` processes (`agent-fanout/references/antigravity-dispatch.md`), native templates in `antigravity/agents/` install with `project-install-agy-agents`, an opt-in `.agents/hooks.json` template denies `npm`, `npx`, `pip`, and `uv pip install`, `project-diff-rules` checks `.agents/skills.json` and plugin slash commands, and `project-preflight` reports `HAS_AGY` and `AGY_GIT_WARNING`. Skills remain the portable fallback when a fresh-context agent is unavailable.

```
/init-project "Python EEG analysis package"
/update-rules project
"Install my user-level instructions for Claude Code, Codex, Copilot, Cursor, and Antigravity"
/epic-dev "build a community dashboard"
/release-prep --minor
"Set up CI for this Python project with ruff and pytest"
"Run the approved plan hands-off with a manager loop and show me the board"
"Process scanned-document.pdf and convert to markdown"
```

### ml-training

Machine-learning work that has to leave the local machine: renting cloud GPUs for training, distillation, benchmark grids, and short-lived serving. The `runpod` skill captures a measured fast-provisioning workflow whose premise is that a pod should be ready in seconds, not minutes.

- **Prebaked images** -- every install, download, and compile happens once in a container image built locally, so the pod only pulls the image, starts `sshd`, and runs the job. Measured 2026-08-12 on RunPod secure cloud: 16 s boot-to-verified on a warm host, 64 s on a cold host (1.9 GB pull), against 8-10 min for pod-side installs. Weights are pulled on the pod, not uploaded: 17 GB from HuggingFace in 34.8 s (about 490 MB/s) with `hf_transfer`.
- **GPU selection** -- GraphQL stock queries (availability is per GPU type *and* count), a pricing ladder that is not monotonic in VRAM (2x A100-SXM at $3.18/hr and 160 GB undercut 1x H100 at $3.29/hr and 80 GB), and a scale ladder that climbs from a single card to a multi-node cluster one rung at a time.
- **Lifecycle templates** -- parameterized `Dockerfile`, `start.sh`, `pod-up.sh`, `pod-run.sh`, and `pod-down.sh` with stage markers, detached `tmux` runs, and results copied back before termination.
- **Fan-out** -- an evaluation grid is embarrassingly parallel, so N independent single-GPU pods cost the same GPU-hours at 1/N the wall-clock; multi-node instant clusters are distributed-training infrastructure and the wrong instrument. Slice by estimated duration rather than item count, queue leftover slices onto whichever pods stock allowed, verify one pod end to end before replicating the launch, and run launchers as detached retry-with-backoff loops with a verification connection after every attempt.
- **Pitfall catalog** -- 19 entries, every one hit on a real billed pod: glibc mismatches between base image and prebuilt binaries, `ssh` sessions not inheriting Docker `ENV`, REST-created pods getting no injected `ssh` key, `rsync` failing `chown` inside the container, a host pool with a container-start bug, a fire-and-forget launch that billed 17 idle minutes, `ssh` eating a loop's stdin so only one pod of a fleet launches, zsh not word-splitting a generated command chain, and `pkill -f` matching and killing its own `ssh` session, Python block-buffering stdout so a healthy log looks dead, and a zero-match `grep` convincing the monitor a healthy pod is unreachable.

```
"Spin up a RunPod pod with 2 GPUs and run this benchmark grid on it"
"My pod spends 10 minutes installing before every run, fix that"
"Which GPU should I rent for a 30B model, 2x A100 or 1x H100?"
"Fetch the results and terminate the pod"
```

## Structure

```
research-skills/
├── .claude-plugin/marketplace.json
├── .agents/plugins/marketplace.json
├── .github/plugin/marketplace.json
├── .memory/                    # Tracked, cross-agent project observations
├── plugins/
│   ├── project/                   # Project lifecycle (init, workflow, CI, Docker, security, docs)
│   ├── grant/                     # Grant proposals (writing, review, figure QA)
│   ├── manuscript/                # Manuscripts (review, writing, formatting)
│   ├── opencite/                  # Literature search and citation management
│   ├── figures/                   # Publication-quality figures + QA
│   ├── presentation/             # Interactive Reveal.js slide decks
│   ├── neuroinformatics/          # BIDS, HED, experiment design
│   └── ml-training/               # Cloud GPU provisioning (RunPod), prebaked images
```

## Requirements

- [Claude Code](https://claude.com/claude-code), [Codex](https://developers.openai.com/codex), [GitHub Copilot CLI](https://docs.github.com/en/copilot), or the [Antigravity CLI](https://antigravity.google/docs) (`agy`)
- For opencite: `opencite` CLI (`uvx opencite`)
- For AI figures and icons: `codex login` for the Codex CLI backend (preferred; no API key needed), with an OpenAI API key for the OpenAI Images API as the fallback. Set `ATLASCLOUD_API_KEY` only when explicitly selecting the Atlas Cloud backend (icons only). Optional: `rembg` + `onnxruntime` for the BiRefNet transparency post-process (one-time ~400 MB model download).
- For figure composition: `svgutils` plus an exporter — Inkscape is detected at runtime (`brew install inkscape`) and `cairosvg` is the no-system-deps fallback.
- For figure QA: `lxml`, `svgelements`, `svgpathtools`, `shapely` for the SVG branch; `pillow`, `pytesseract` for the raster branch; AST analysis for the plot-script branch (no extra deps).
- For plot styling: matplotlib, seaborn, plotly, plotnine, and SciencePlots via `uv run --with` (on-the-fly).
- For PDF conversion: poppler (`brew install poppler` on macOS)
- For presentations: [agentic-presentation-builder](https://github.com/neuromechanist/agentic-presentation-builder), run through its `apb` command-line tool with `bunx github:neuromechanist/agentic-presentation-builder#<tag>` (no clone needed; the skill can keep a managed cache clone for repeated validation)
- For BIDS validation: bids-validator (`bunx bids-validator`)
- For experiment design: PsychoPy to run the generated experiments, and `pylsl` (`uv add pylsl`) for LSL markers
- For manager-loop: `python3` (standard library only) for the board helper `manager_board.py`, and an authenticated `gh` for pull request checks and merges; the board's write lock needs a Portable Operating System Interface (POSIX) system (macOS, Linux, or Windows Subsystem for Linux)
- For cloud GPU pods: Docker with `buildx` and a container registry login, a RunPod API key, and a dedicated `ssh` key pair whose public half is passed to each pod
- For OCR: Mistral API key (optional, tesseract as offline fallback)

## Skills vs commands

Skills are the preferred surface for agent-callable capabilities and auto-trigger from their description in Claude Code, Codex, Copilot CLI, and Antigravity. Commands are kept only for workflows that benefit from explicit `/command args` orchestration (epic/sprint management, project init, version bumps). Each plugin's skills are listed in the table above; describe your task in natural language and the matching skill will load.

## Cross-agent instructions

Use `AGENTS.md` as the shared project instruction file. `CLAUDE.md` imports it with `@AGENTS.md`, then leaves room for Claude Code-only plugin, skill, command, or MCP notes. Use `.memory/` for durable, non-binding observations that any agent or human can review; keep `.context/decisions/` for binding ADRs and `.context/` for analysis. Use `install-user-instructions` for personal defaults across Claude Code, Codex, Copilot CLI, Cursor, and Antigravity; keep repository files limited to project facts and tool-specific deltas so global rules are not repeated downstream.

## Versioning

- Each plugin has independent versioning in its `plugin.json`
- Adding a skill to an existing plugin = plugin minor bump
- Adding a new plugin = marketplace minor bump (0.x.0)
- Adding or updating a skill within an existing plugin = marketplace patch bump (0.x.y)

## Notes

The `opencite` plugin included here is a snapshot of the standalone [`neuromechanist/opencite`](https://github.com/neuromechanist/opencite) plugin. If you have already installed that standalone plugin, do not install it again from this marketplace; having both installed will create duplicate skills.

## License

BSD-3-Clause
