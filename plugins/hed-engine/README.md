# hed-engine

This plugin connects Claude Code and GitHub Copilot command-line interface (CLI) to the language server for Hierarchical Event Descriptors (HED).
When an agent edits a Brain Imaging Data Structure (BIDS) sidecar (`.json`) or an events file (`.tsv`),
the server checks the HED tags and reports errors such as `TAG_INVALID`; see [What was tested](#what-was-tested) for the hosts where this was seen to work.
The server also answers hover and completion requests from a host that makes them.
The plugin holds only the server declaration; the server itself is the `hed-lsp-server` package from [hed-lsp](https://github.com/hed-standard/hed-lsp).

> [!WARNING]
> **This plugin works only after `hed-lsp-server` is published on npm by the HED project.**
> Until then, do not enable it and do not run `npx -y hed-lsp-server`:
> npm does not reserve the name, so whoever registers it first decides what that command runs on your computer.
> Before you enable the plugin, check that `npm view hed-lsp-server repository.url` names `hed-standard/hed-lsp`.

## Requirements

- Node.js 22 or later, with `npx` on the `PATH` of the shell that starts the agent.
- A terminal session: Claude Code does not start plugin language servers in cloud sessions.

The plugin starts the server with `npx -y hed-lsp-server`.
Install the package once before you enable the plugin, because the download is large (one dependency takes about 287 MB) and the agent may give up waiting:

```bash
npm install -g hed-lsp-server
```

On Linux x64, set `ONNXRUNTIME_NODE_INSTALL=skip` for that install to leave out graphics processing unit (GPU) libraries that the server does not use.

## Enable it

The server handles every `.json` and `.tsv` file the agent edits, and reports on any JSON file with a `HED` key.
Turn the plugin on for projects with HED annotations, not everywhere.

**Claude Code** installs the plugin disabled:

```bash
claude plugin install hed-engine@research-skills
claude plugin enable hed-engine@research-skills
```

Turn it off again with `claude plugin disable hed-engine@research-skills`.

**Copilot CLI** has no disabled-by-default setting, so the plugin is active as soon as you install it:

```bash
copilot plugin install hed-engine@research-skills
```

Turn it off with `copilot plugin disable hed-engine`.
In a session, `/lsp test hed` checks that the server starts.

**Codex** and the **Antigravity CLI** (`agy`) have no language server support in plugins.
The plugin is not in the Codex marketplace, and it adds nothing in Antigravity.

## What was tested

Tested on 2026-12-23 with Claude Code 2.1.358 on macOS and a package built from the hed-lsp source, because the package is not on npm:

- **Claude Code, `.json`:** after the agent wrote a sidecar with an invalid tag, the server started and the agent received its `TAG_INVALID` diagnostic.
  The diagnostic came with a later step, not with the edit itself: the server took about 7 seconds to start and check the file.
- **Claude Code in a temporary folder:** in two runs in a session scratchpad folder under `/private/tmp`, Claude Code loaded the declaration but never started the server, and logged no reason.
  If you see no diagnostics, try a normal project folder that you have trusted.
- **Not tested in an agent:** `.tsv` files, hover and completion, and Copilot CLI.

## What leaves your computer

The plugin sends the server no settings, so the server uses its defaults:
the local engine, with semantic search (suggestions by meaning) off.

- No HED string leaves your computer through the server.
  The agent itself still sends what it reads, diagnostics included, to its model provider.
- The server downloads HED schemas from GitHub and keeps them in `~/.cache/hed-lsp/schemas`.
- No model is downloaded until the client's settings turn semantic search on; that download is about 600 MB.

A client that sends settings can choose the public engine at `https://hedtools.org/hed-lsp` instead, and your HED strings then go to that engine.
See [Use with other editors and agents](https://github.com/hed-standard/hed-lsp/blob/main/docs/tools.md#use-with-other-editors-and-agents) for the setting,
and the [privacy statement of the public engine](https://github.com/hed-standard/hed-lsp#privacy-statement-of-the-public-engine).

## Writing annotations

To write HED annotations and look up tags, use the `hed-annotation` skill in the `neuroinformatics` plugin.
It works on every agent this marketplace supports and sends HED strings to the public engine.
