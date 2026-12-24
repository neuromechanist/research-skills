# Research Skills

Research Skills is a cross-agent plugin marketplace for academic research and development workflows. It ships **skills**, agent-callable capabilities that auto-trigger from natural-language intent, covering the parts of a research group's work that artificial intelligence (AI) coding agents are good at automating: literature search, grant writing, manuscript preparation, publication figures, presentations, project lifecycle management, neuroinformatics data standards, and cloud graphics processing unit (GPU) provisioning for model training.

It targets four agent runtimes from one shared set of skill definitions: [Claude Code](https://claude.com/claude-code), [OpenAI Codex](https://developers.openai.com/codex), [GitHub Copilot command-line interface (CLI)](https://docs.github.com/en/copilot), and the [Antigravity CLI](https://antigravity.google/docs) (`agy`).

!!! tip "Learn it hands-on"
    This marketplace is taught week-by-week in the free [Agentic Research Course](https://courses.osc.earth/agentic-research/) from the Open Science Collective.

## Plugins

| Plugin | What it does |
|---|---|
| [Project](plugins/project.md) | Epics/worktrees, pull request (PR) review, continuous integration and delivery (CI/CD), debugging, agent fan-out, [hands-off manager loops](plugins/project.md#manager-loops) |
| [Grant](plugins/grant.md) | National Institutes of Health (NIH) and National Science Foundation (NSF) proposal writing, review, figure quality assurance (QA) |
| [Manuscript](plugins/manuscript.md) | Literature review, peer review, writing, journal formatting |
| [Opencite](plugins/opencite.md) | Literature search, citation management, Portable Document Format (PDF) retrieval |
| [Figures](plugins/figures.md) | Publication-quality figure composition and QA, AI figure generation, transparent icons, and a per-project theme bible |
| [Presentation](plugins/presentation.md) | Interactive Reveal.js slide decks |
| [Neuroinformatics](plugins/neuroinformatics.md) | Brain Imaging Data Structure (BIDS) conversion, Hierarchical Event Descriptors (HED) annotation, experiment design |
| [ML Training](plugins/ml-training.md) | Cloud GPU provisioning, prebaked images, cost control |
| [HED Engine](plugins/hed-engine.md) | HED language server: diagnostics, hover, and completion while an agent edits events files (Claude Code and Copilot CLI) |

!!! info "New to AI coding agents?"
    Begin at [Start Here](start-here.md): install the plugins for your agent and run your first three tasks in about five minutes.

Then read [Fundamentals](fundamentals.md) to see how skills, agents, commands, and model tiers fit together, or [Install](install.md) for the detailed per-agent reference.

!!! tip "Have a job in mind?"
    The [Guides](guides/index.md) walk through whole tasks step by step: writing a grant, reviewing a paper, running an epic, making a figure, running a manager loop, and converting data to BIDS.
    To look up a single skill, agent, or command, use the [Reference](reference/index.md).
