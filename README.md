# Research Skills

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.20696515.svg)](https://doi.org/10.5281/zenodo.20696515)

Cross-agent marketplace for academic research workflows and development tooling.
Install individual plugins for literature search, grant proposals, manuscript preparation, figures, presentations, project lifecycle management, neuroinformatics, and cloud graphics processing unit (GPU) provisioning for model training.
The same skills run in four agent runtimes: Claude Code, Codex, GitHub Copilot CLI, and the Antigravity CLI (`agy`).

**Documentation: https://neuromechanist.github.io/research-skills/**

> [!TIP]
> This marketplace is taught week-by-week in the free [Agentic Research Course](https://courses.osc.earth/agentic-research/) from the Open Science Collective.

## Install

A short command block per runtime adds the marketplace or installs the plugins.
[Start Here](https://neuromechanist.github.io/research-skills/start-here/) walks through a first install and a first task;
[Install](https://neuromechanist.github.io/research-skills/install/) covers per-plugin requirements, updates, the HTTPS fallback for Claude Code, and the optional Antigravity agent installer.

```bash
# Claude Code: add the marketplace, then install plugins with /plugin or `claude plugin install <name>@research-skills`
claude plugin marketplace add neuromechanist/research-skills

# Codex: add the marketplace, then install plugins from /plugins
codex plugin marketplace add neuromechanist/research-skills

# GitHub Copilot CLI: add the marketplace, then install each plugin you want (example: project)
copilot plugin marketplace add neuromechanist/research-skills
copilot plugin install project@research-skills

# Antigravity: installs every plugin at once; rerun to update
agy plugin install https://github.com/neuromechanist/research-skills
```

Each plugin is independent, so install only the ones you need.

## Plugins

Skills load on their own when a request matches them; slash commands are reserved for workflows that need an explicit entry point.
Each plugin has its own page on the documentation site.

| Plugin | Version | Description | Skills | Commands |
|--------|---------|-------------|--------|----------|
| **project** | 0.17.0 | Project lifecycle with startup preflight, bounded native PR review panels, tracked cross-agent project memory, init, cross-agent user instructions, universal model routing, epic workflow, onboarding, planning, engineering loop, manager loop with a live board, debugging, agent fan-out, CI/CD, Docker, security, doc-processing | `init-project`, `project-preflight`, `update-rules`, `install-user-instructions`, `workflow-reference`, `epic-dev`, `pr-review-toolkit`, `codebase-onboarding`, `implementation-planning`, `engineering-loop`, `manager-loop`, `debugging`, `model-router`, `agent-fanout`, `ci-scaffolding`, `docker-packaging`, `security-audit`, `document-processing` | `/init-project`, `/update-rules`, `/epic-dev`, `/epic-status`, `/release-prep` |
| **grant** | 0.6.2 | National Institutes of Health (NIH) and National Science Foundation (NSF) grant proposal writing, including Small Business Innovation Research and Small Business Technology Transfer (SBIR/STTR) applications, merit/readability review, and figure quality assurance (QA) | `grant-writing`, `grant-review`, `grant-figure-qa` | -- |
| **manuscript** | 0.12.2 | Academic manuscript multi-phase + single-pass lit review, peer review, writing, semantic-line-break-safe journal formatting, Word/DOCX draft templates with inline or end-of-document figures, and a fresh-context humanizer editor agent | `lit-review`, `paper-review`, `manuscript-writing`, `manuscript-formatting`, `humanizer` | -- |
| **opencite** | 0.3.3 | Literature search, citation management, PDF retrieval | `opencite` | -- |
| **figures** | 0.14.2 | Publication-quality figures plugin (eight skills + QA agent; explicit Atlas Cloud icon backend) | `scientific-figure`, `figure-bible`, `transparent-icons`, `svg-figure`, `svg-primitives`, `ai-full-figure`, `plot-styling`, `figure-qa` | -- |
| **presentation** | 0.2.5 | Interactive Reveal.js presentations from JSON | `presentation-builder` | -- |
| **neuroinformatics** | 0.4.1 | Brain Imaging Data Structure (BIDS) conversion/validation, Hierarchical Event Descriptors (HED) annotation, PsychoPy experiment design | `bids-conversion`, `experiment-design`, `hed-annotation` | -- |
| **ml-training** | 0.1.1 | Cloud GPU provisioning: prebaked images, pod lifecycle scripts, GPU selection, cost control | `runpod` | -- |
| **hed-engine** | 0.1.0 | HED language server for `.json` sidecars and `.tsv` events files, for Claude Code (disabled by default) and Copilot CLI; works once `hed-lsp-server` is published on npm | -- | -- |

The `opencite` plugin here is a snapshot of the standalone [`neuromechanist/opencite`](https://github.com/neuromechanist/opencite) plugin; install one or the other, not both, or the skills appear twice.

## Learn more

- [Fundamentals](https://neuromechanist.github.io/research-skills/fundamentals/): skills, agents, and commands, model tiers, and the review, epic, and manager loops.
- [Guides](https://neuromechanist.github.io/research-skills/guides/): task-oriented walkthroughs.
- [Plugins](https://neuromechanist.github.io/research-skills/#plugins): one page per plugin, with example prompts.
- [Reference](https://neuromechanist.github.io/research-skills/reference/): every skill, agent, command, and helper script, generated from the plugin files.
- [Cross-Agent Compatibility](https://neuromechanist.github.io/research-skills/cross-agent-compatibility/): how each runtime registers plugins, skills, and agents.
- [Contributing](https://neuromechanist.github.io/research-skills/contributing/): versioning, the validation gate, and docs conventions.
- [Changelog](CHANGELOG.md): release history; releases without an entry there are in the [GitHub releases](https://github.com/neuromechanist/research-skills/releases).

## Citation

The repository is archived on Zenodo; cite it with the DOI above or the metadata in [`CITATION.cff`](CITATION.cff).

## License

BSD-3-Clause
