# Install

This is the detailed install reference for each agent.
For the five-minute version, see [Start Here](start-here.md).

## Requirements

You need one of the supported agents, each a command-line interface (CLI):
[Claude Code](https://code.claude.com/docs/en/setup), [Codex](https://developers.openai.com/codex), [GitHub Copilot CLI](https://docs.github.com/en/copilot), or the [Antigravity CLI](https://antigravity.google/docs) (`agy`).
Each plugin's own page also notes its runtime tools.

- For opencite: `opencite` CLI (`uvx opencite`)
- For artificial intelligence (AI) figures and icons: `codex login` for the Codex CLI backend (preferred; no application programming interface (API) key needed), with an OpenAI API key for the OpenAI Images API as the fallback.
  Set `ATLASCLOUD_API_KEY` only when explicitly selecting the Atlas Cloud backend (icons only).
  Optional: `rembg` + `onnxruntime` for the BiRefNet transparency post-process (one-time ~400 MB model download).
- For figure composition: `svgutils` plus an exporter; Inkscape is detected at runtime (`brew install inkscape`) and `cairosvg` is the no-system-deps fallback.
- For figure quality assurance (QA): `lxml`, `svgelements`, `svgpathtools`, `shapely` for the Scalable Vector Graphics (SVG) branch; `pillow`, `pytesseract` for the raster branch; abstract syntax tree (AST) analysis for the plot-script branch (no extra deps).
- For plot styling: matplotlib, seaborn, plotly, plotnine, and SciencePlots via `uv run --with` (on-the-fly).
- For PDF conversion: poppler (`brew install poppler` on macOS)
- For presentations: [agentic-presentation-builder](https://github.com/neuromechanist/agentic-presentation-builder), run through its `apb` command-line tool with `bunx github:neuromechanist/agentic-presentation-builder#<tag>` (no clone needed; the skill can keep a managed cache clone for repeated validation)
- For Brain Imaging Data Structure (BIDS) validation: bids-validator (`bunx bids-validator`)
- For experiment design: PsychoPy to run the generated experiments, and `pylsl` (`uv add pylsl`) for Lab Streaming Layer (LSL) markers
- For manager-loop: `python3` (standard library only) for the board helper `manager_board.py`, and an authenticated `gh` for pull request checks and merges; the board's write lock needs a Portable Operating System Interface (POSIX) system (macOS, Linux, or Windows Subsystem for Linux (WSL))
- For cloud graphics processing unit (GPU) pods: Docker with `buildx` and a container registry login, a RunPod API key, and a dedicated `ssh` key pair whose public half is passed to each pod
- For optical character recognition (OCR): Mistral API key (optional, tesseract as offline fallback)

How skills trigger and when commands are used is explained in [Fundamentals](fundamentals.md#skills-vs-commands).

## Claude Code

In Claude Code, type `/plugin`, select **Add marketplace**, enter:

```text
neuromechanist/research-skills
```

Then select which plugins to install.
Each plugin is independent.

Install all plugins from the CLI.
The loop leaves out `hed-engine`, which needs its own setup; see [HED Engine](plugins/hed-engine.md).

```bash
claude plugin marketplace add neuromechanist/research-skills
for p in project grant manuscript opencite figures presentation neuroinformatics ml-training; do
  claude plugin install "$p@research-skills"
done
```

If `marketplace add` fails with a permission or host-key error (no GitHub Secure Shell (SSH) key), add the marketplace over HTTPS instead:

```bash
claude plugin marketplace add https://github.com/neuromechanist/research-skills.git
```

Check the result with `claude plugin list`.
To update, refresh the catalog, then update each plugin, and restart Claude Code:

```bash
claude plugin marketplace update research-skills
for p in project grant manuscript opencite figures presentation neuroinformatics ml-training; do
  claude plugin update "$p@research-skills"
done
```

## Codex

Codex can use the native repo marketplace at `.agents/plugins/marketplace.json`; the Claude-compatible `.claude-plugin/marketplace.json` remains for legacy-compatible installs.

Add the GitHub marketplace:

```bash
codex plugin marketplace add neuromechanist/research-skills
```

Or a local checkout instead:

```bash
codex plugin marketplace add ./path/to/research-skills
```

Each plugin also has a native `.codex-plugin/plugin.json` manifest.
Open `/plugins` in Codex and install the plugins you need, or install all of them from the shell:

```bash
for p in project grant manuscript opencite figures presentation neuroinformatics ml-training; do
  codex plugin add "$p@research-skills"
done
```

Check the result with `codex plugin list --marketplace research-skills`: the eight plugins appear marked as installed.
Inside Codex, `/plugins` shows the same list.

To update, refresh the marketplace snapshot, then run the add loop again:

```bash
codex plugin marketplace upgrade research-skills
for p in project grant manuscript opencite figures presentation neuroinformatics ml-training; do
  codex plugin add "$p@research-skills"
done
```

## Antigravity

The Antigravity CLI (`agy`) converts the Claude marketplace on install and installs every plugin at once; rerun the same command to update.
`agy` cannot register a third-party catalog, so `name@marketplace` installs do not work here.

```bash
agy plugin install https://github.com/neuromechanist/research-skills
```

Check the result with `agy plugin list`.

The converter copies plugin agents, but `agy`'s loader skips them because their Claude frontmatter is not valid `agy` agent frontmatter,
so install the native review and QA agents with the installer (optional):

```bash
~/.gemini/config/plugins/project/scripts/project-install-agy-agents --scope user
```

Rerun `project-install-agy-agents` after `agy plugin install` updates the plugins, so the installed agents match the new templates.

Commands become skills named `project-cmd-<name>`, and exact-tier reviews run as headless `agy -p` processes;
see [Cross-Agent Compatibility](cross-agent-compatibility.md#antigravity).

On macOS, `/usr/bin/git` is the Xcode shim, and it fails inside the `agy` sandbox (`xcode-select: unable to read data link`).
Use the Command Line Tools git or Homebrew git, with Homebrew git ahead of `/usr/bin` on `PATH`.

## GitHub Copilot CLI

Copilot CLI can use the native marketplace at `.github/plugin/marketplace.json`.
Each plugin also has a native `.github/plugin/plugin.json` manifest.

```bash
copilot plugin marketplace add neuromechanist/research-skills
copilot plugin marketplace browse research-skills
copilot plugin install project@research-skills
```

Install all the plugins that ship skills.
The loop leaves out `hed-engine`, which needs its own setup; see [HED Engine](plugins/hed-engine.md).

```bash
for p in project grant manuscript opencite figures presentation neuroinformatics ml-training; do
  copilot plugin install "$p@research-skills"
done
```

Check the result with `copilot plugin list`.
To update, run `copilot plugin marketplace update research-skills`, then `copilot plugin update --all`.

## Optional personal defaults

After installing the project plugin, ask it to install user-level instructions:

```text
Install my user instructions for Claude Code, Codex, Copilot CLI, Cursor, and Antigravity.
```

The `install-user-instructions` skill asks which systems you actually want, previews each change, and uses the documented user surface for each tool.
General personal defaults stay at user scope; repository `AGENTS.md` and tool-specific adapters keep only project facts and deltas.

See [Cross-Agent Compatibility](cross-agent-compatibility.md) for the researched registration paths and source links behind each of these install commands.
