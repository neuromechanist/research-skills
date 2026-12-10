# Start Here

This page gets you from nothing to a working research assistant in about five minutes.
Pick the artificial intelligence (AI) coding agent you use, follow its tab, and then try the three tasks below.
If you have not chosen an agent yet, any of them works; Claude Code is the one this marketplace is developed on.

An AI coding agent is a command-line interface (CLI) program: it runs in your terminal, reads and edits files in your project, and runs commands for you.
A plugin adds skills to it: packaged instructions that load on their own when your request matches them.

Before you start, you need:

- An account or plan for your agent: a Claude subscription or an Anthropic application programming interface (API) key for Claude Code, a ChatGPT plan or an OpenAI API key for Codex, a Google account for Antigravity, or a GitHub Copilot plan for Copilot CLI.
- A Portable Operating System Interface (POSIX) shell for the install loops: macOS, Linux, Windows Subsystem for Linux (WSL), or Git Bash; not PowerShell.

=== "Claude Code"

    **Prerequisites**

    - Claude Code: follow the [official setup guide](https://code.claude.com/docs/en/setup), then run `claude` once and sign in.
    - [git](https://git-scm.com/downloads) and [uv](https://docs.astral.sh/uv/), the Python package manager several skills use.

    **Install all eight plugins**

    ```bash
    claude plugin marketplace add neuromechanist/research-skills
    for p in project grant manuscript opencite figures presentation neuroinformatics ml-training; do
      claude plugin install "$p@research-skills"
    done
    ```

    If `marketplace add` fails with a permission or host-key error (no GitHub Secure Shell (SSH) key), use `claude plugin marketplace add https://github.com/neuromechanist/research-skills.git` instead.

    **Check it worked**

    ```bash
    claude plugin list
    ```

    The list shows eight entries ending in `@research-skills`, each `enabled`.
    Then start `claude` in any folder and ask:

    ```text
    Find five recent papers on electroencephalography (EEG) source localization and give me their Digital Object Identifiers (DOIs).
    ```

    Claude Code loads the `opencite` skill and searches the literature databases.
    The agent asks permission before running `uvx opencite`; approve it.
    Warnings about missing API keys are expected, and the search still uses the other sources.

    **Updates**

    Refresh the catalog, update every plugin, and restart Claude Code:

    ```bash
    claude plugin marketplace update research-skills
    for p in project grant manuscript opencite figures presentation neuroinformatics ml-training; do
      claude plugin update "$p@research-skills"
    done
    ```

=== "Codex"

    **Prerequisites**

    - Codex: follow the [official Codex CLI guide](https://developers.openai.com/codex/cli), then run `codex login` to sign in.
    - [git](https://git-scm.com/downloads) and [uv](https://docs.astral.sh/uv/), the Python package manager several skills use.

    **Install all eight plugins**

    ```bash
    codex plugin marketplace add neuromechanist/research-skills
    for p in project grant manuscript opencite figures presentation neuroinformatics ml-training; do
      codex plugin add "$p@research-skills"
    done
    ```

    You can also open `/plugins` inside Codex and install plugins from the list.

    **Check it worked**

    ```bash
    codex plugin list --marketplace research-skills
    ```

    The eight plugins appear marked as installed; inside Codex, `/plugins` shows the same list.
    Then start `codex` in any folder and ask:

    ```text
    Find five recent papers on electroencephalography (EEG) source localization and give me their Digital Object Identifiers (DOIs).
    ```

    Codex loads the `opencite` skill and searches the literature databases.
    The agent asks permission before running `uvx opencite`; approve it.
    Warnings about missing API keys are expected, and the search still uses the other sources.

    **Updates**

    Refresh the marketplace snapshot, then run the add loop again:

    ```bash
    codex plugin marketplace upgrade research-skills
    for p in project grant manuscript opencite figures presentation neuroinformatics ml-training; do
      codex plugin add "$p@research-skills"
    done
    ```

=== "Antigravity"

    **Prerequisites**

    - The Antigravity CLI, `agy`: follow the [official Antigravity docs](https://antigravity.google/docs), then run `agy` once and sign in with your Google account.
    - [git](https://git-scm.com/downloads) and [uv](https://docs.astral.sh/uv/), the Python package manager several skills use.

    !!! warning "macOS: use a real git"
        On macOS, `/usr/bin/git` is a shim that calls Xcode, and it fails inside `agy`'s sandbox (`xcode-select: unable to read data link`).
        The Command Line Tools git (`/Library/Developer/CommandLineTools/usr/bin/git`) or Homebrew git (`brew install git`) works.
        Put Homebrew git ahead of `/usr/bin` on your `PATH`.

    **Install all eight plugins**

    One command installs the whole marketplace:

    ```bash
    agy plugin install https://github.com/neuromechanist/research-skills
    ```

    **Check it worked**

    ```bash
    agy plugin list
    ```

    The list shows eight plugins (`figures`, `grant`, `manuscript`, `ml-training`, `neuroinformatics`, `opencite`, `presentation`, `project`), each `enabled`.
    Then start `agy` in any folder and ask:

    ```text
    Find five recent papers on electroencephalography (EEG) source localization and give me their Digital Object Identifiers (DOIs).
    ```

    Antigravity loads the `opencite` skill and searches the literature databases.
    The agent asks permission before running `uvx opencite`; approve it.
    Warnings about missing API keys are expected, and the search still uses the other sources.

    **Updates**

    Run the same install command again; it replaces the installed copies with the latest version.

=== "Copilot CLI"

    **Prerequisites**

    - GitHub Copilot CLI: follow the [official install guide](https://docs.github.com/en/copilot/how-tos/set-up/install-copilot-cli), then run `copilot` and type `/login` to sign in.
    - [git](https://git-scm.com/downloads) and [uv](https://docs.astral.sh/uv/), the Python package manager several skills use.

    **Install all eight plugins**

    ```bash
    copilot plugin marketplace add neuromechanist/research-skills
    for p in project grant manuscript opencite figures presentation neuroinformatics ml-training; do
      copilot plugin install "$p@research-skills"
    done
    ```

    **Check it worked**

    ```bash
    copilot plugin list
    ```

    The list shows the eight plugins from `research-skills`.
    Then start `copilot` in any folder and ask:

    ```text
    Find five recent papers on electroencephalography (EEG) source localization and give me their Digital Object Identifiers (DOIs).
    ```

    Copilot CLI loads the `opencite` skill and searches the literature databases.
    The agent asks permission before running `uvx opencite`; approve it.
    Warnings about missing API keys are expected, and the search still uses the other sources.

    **Updates**

    Refresh the catalog, then update every installed plugin:

    ```bash
    copilot plugin marketplace update research-skills
    copilot plugin update --all
    ```

## Your first three tasks

Describe what you want in plain words; the matching skill loads by itself.

1. **Search the literature.**
   "Find the most cited papers on mobile brain imaging since 2020 and export them as BibTeX."
   The [Opencite](plugins/opencite.md) plugin searches Semantic Scholar, OpenAlex, and PubMed and manages the citations.
2. **Review a manuscript or a grant.**
   "Review this PDF as a peer reviewer: paper.pdf" for a manuscript, or, for a National Institutes of Health (NIH) R01 research grant, "Review my R01 as an NIH reviewer: proposal.pdf".
   The [Manuscript](plugins/manuscript.md) plugin handles peer review, and the [Grant](plugins/grant.md) plugin scores proposals.
3. **Start or onboard a project.**
   "Set up this folder as a new research project," or, in an existing repository, "Explore this codebase and map its architecture."
   The [Project](plugins/project.md) plugin scaffolds project instructions and continuous integration, and maps an unfamiliar codebase before you change it.

## Next

- [Fundamentals](fundamentals.md): what skills, agents, and commands are, how model tiers work, and how the review and epic loops run.
- [Install](install.md): the detailed install reference for each agent, requirements per plugin, and optional extras.
- [Guides](guides/index.md): step-by-step walkthroughs for common jobs, such as writing a grant or running an epic.
- [Reference](reference/index.md): every skill, agent, command, and helper script, with the platforms each runs on.
