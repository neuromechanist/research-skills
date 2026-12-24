# HED Engine

The `hed-engine` plugin connects Claude Code and GitHub Copilot command-line interface (CLI) to the language server for Hierarchical Event Descriptors (HED).
Use it when an agent edits HED annotations in a Brain Imaging Data Structure (BIDS) dataset:
the server checks each edited file and reports invalid tags to the agent.
This was tested in Claude Code with `.json` sidecars; `.tsv` files and Copilot CLI are not tested yet, as the [plugin README](https://github.com/neuromechanist/research-skills/blob/main/plugins/hed-engine/README.md#what-was-tested) records.

!!! warning "Works only after the server is published"
    The plugin runs `npx -y hed-lsp-server`, and `hed-lsp-server` must first be published on npm by the HED project.
    Until then, do not enable the plugin and do not run that command:
    npm does not reserve the name, so whoever registers it first decides what the command runs on your computer.
    Check that `npm view hed-lsp-server repository.url` names `hed-standard/hed-lsp` before you enable it.

## Diagnostics while the agent edits

The server handles JavaScript Object Notation (JSON) sidecars (`.json`) and events files in tab-separated values (`.tsv`).
Diagnostics reach the agent a step or so after an edit, once the server has started and checked the file.
The server reports on any JSON file with a `HED` key, so turn the plugin on for projects with HED annotations, not everywhere.

It needs Node.js 22 or later.
Install the server once, because the first download is large, then install and enable the plugin:

=== "Claude Code"

    The plugin installs disabled.

    ```bash
    npm install -g hed-lsp-server
    claude plugin install hed-engine@research-skills
    claude plugin enable hed-engine@research-skills
    ```

    Claude Code does not start plugin language servers in cloud sessions.

=== "Copilot CLI"

    Copilot CLI has no disabled-by-default setting, so the plugin is active as soon as you install it.

    ```bash
    npm install -g hed-lsp-server
    copilot plugin install hed-engine@research-skills
    ```

Codex and the Antigravity CLI (`agy`) have no language server support in plugins.
The plugin is not in the Codex marketplace, and it adds nothing in Antigravity.

## What leaves your computer

The plugin sends the server no settings, so checking runs on your computer with semantic search (suggestions by meaning) off, and the server sends no HED string anywhere.
The agent itself still sends what it reads, diagnostics included, to its model provider.
The server downloads HED schemas from GitHub; no model is downloaded until the client's settings turn semantic search on.
The [plugin README](https://github.com/neuromechanist/research-skills/blob/main/plugins/hed-engine/README.md) covers the public engine and its privacy statement.

## Skills

None: the plugin holds only the language server declaration, so the [hed-engine reference](../reference/hed-engine.md) lists no skills or agents.
To write annotations and look up tags, use [hed-annotation](../reference/neuroinformatics.md#skill-hed-annotation) in the [Neuroinformatics](neuroinformatics.md) plugin, which works on every agent.

## Try it

```
"Add HED annotations to task-rest_events.json and fix every diagnostic the HED server reports"
"Fix the invalid HED tags in sub-01_task-oddball_events.tsv"
```

## Learn more

The [Agentic Research Course](https://courses.osc.earth/agentic-research/) week 9, "Neuroinformatics," covers HED; it does not cover this plugin.
