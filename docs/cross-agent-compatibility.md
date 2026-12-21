# Cross-Agent Compatibility

This marketplace keeps Claude Code support while adding documented registration paths for Codex, GitHub Copilot CLI, and the Antigravity CLI (`agy`).

## Shared Instructions

Use `AGENTS.md` as the shared source of truth for repository instructions. Codex reads `AGENTS.md` before work and layers global, project, and nested instructions by directory precedence. GitHub Copilot supports repository agent instructions through `AGENTS.md`; Copilot cloud agent also supports root `CLAUDE.md` and `GEMINI.md`.

`CLAUDE.md` should remain a Claude Code adapter:

```markdown
@AGENTS.md

## Claude Code Specific Instructions

Append Claude-only plugin, skill, command, or MCP guidance here.
```

General personal defaults belong at user scope, not copied into every
repository. The project plugin's `install-user-instructions` skill asks which
systems to configure, previews each destination, and manages only a marked
block while preserving surrounding content.

| System | Supported user instruction surface | Verification |
| --- | --- | --- |
| Claude Code | `${CLAUDE_CONFIG_DIR:-~/.claude}/CLAUDE.md` | `/memory` |
| OpenAI Codex | `${CODEX_HOME:-~/.codex}/AGENTS.md` | Start a fresh Codex run and ask it to summarize current instructions |
| GitHub Copilot CLI | `${COPILOT_HOME:-~/.copilot}/copilot-instructions.md` | `/instructions` |
| Cursor | **Cursor Settings > Rules** (User Rules) | Inspect User Rules, then start a fresh Agent chat |
| Antigravity | `~/.gemini/GEMINI.md` (shared with Gemini CLI) | Start a fresh `agy` session and ask it to summarize its global rules |

Cursor does not document a stable editable file path for UI User Rules, so the
installer provides a copy/paste block instead of fabricating a home-directory
file. Repository `.cursor/rules` remains project-scoped, while `.cursorrules`
is legacy.

Antigravity may also load `~/.gemini/AGENTS.md`, `~/.gemini/config/AGENTS.md`, or `~/.gemini/config/GEMINI.md`;
its docs list these files as alternatives without a precedence rule.
The installer warns, without refusing, when one of them already holds the managed block or other content, so the same rules do not load twice,
and it refuses a result above Antigravity's 24,000-byte per-file cap instead of letting `agy` truncate it.

## Claude Code

Claude Code uses the existing marketplace manifest:

```bash
claude plugin marketplace add neuromechanist/research-skills
claude plugin install project@research-skills
```

The canonical Claude marketplace file remains `.claude-plugin/marketplace.json`.

## Codex

Codex supports repository marketplaces at `.agents/plugins/marketplace.json` and legacy-compatible marketplaces at `.claude-plugin/marketplace.json`. This repo includes the native `.agents/plugins/marketplace.json` so a checkout can be used directly as a Codex marketplace root:

```bash
codex plugin marketplace add neuromechanist/research-skills
codex plugin marketplace add ./path/to/research-skills
```

Codex skills are directories containing `SKILL.md` files with `name` and `description` frontmatter. The native `.codex-plugin/plugin.json` manifests point at the existing `plugins/<name>/skills/` trees. Claude Code commands stay declared in the `.claude-plugin/plugin.json` manifests, and Claude Code picks up bundled agents from each plugin's `agents/*.md` without a manifest field; Copilot agent templates are exposed through native `.github/plugin/plugin.json` manifests.

Codex custom subagents are separate from plugin skills. Current Codex docs define custom agents as standalone TOML files under `~/.codex/agents/` for personal scope or `.codex/agents/` for project scope, with required `name`, `description`, and `developer_instructions` fields. Optional fields include `model`, `model_reasoning_effort`, sandbox settings, MCP servers, and skills. `/agent` inspects and switches active threads. For review/QA surfaces in this marketplace, keep `agents/templates/*.toml` as opt-in Codex custom-agent templates.

The project workflow routes Codex roles by tier: Sol at `xhigh` for the
driver, architecture, phase planning, supervision, and synthesis; Sol at
`medium` for the loop manager; Sol at `high` for hard implementation; Terra at `high` for straightforward
implementation; Sol at `medium` for review; and Luna at `max` only for
brute-force, fully specified edits. Exact aliases are used only when the
current account exposes them. The project plugin ships opt-in
`phase-planner.toml` and `implementation-worker.toml` templates that pin Sol
and Terra for local Codex custom agents.

## GitHub Copilot CLI

Copilot CLI supports marketplaces through `.github/plugin/marketplace.json` and also looks for `.claude-plugin/marketplace.json`. This repo includes `.github/plugin/marketplace.json` for the native Copilot path:

```bash
copilot plugin marketplace add neuromechanist/research-skills
copilot plugin marketplace browse research-skills
copilot plugin install project@research-skills
```

Copilot CLI plugin manifests support component path fields including `skills`, `commands`, and `agents`; `agents` points to directories containing `.agent.md` files.
Every plugin in this repo now has a native per-plugin `.github/plugin/plugin.json` manifest.
Plugins with review/QA agents expose `agents/templates/` as the Copilot `agents` component path.
The `project` plugin's Copilot manifest also sets `commands` to `./commands/`, so its five slash commands (`/init-project`, `/update-rules`, `/epic-dev`, `/epic-status`, and `/release-prep`) are available in Copilot CLI as well as Claude Code.
The `agents/*.md` files remain Claude Code agent shells; `agents/templates/*.agent.md` are the Copilot custom-agent files.

Copilot custom-agent files use YAML frontmatter where `description` is required and the Markdown body defines the agent behavior. Optional frontmatter includes `name`, `tools`, `model`, `target`, `disable-model-invocation`, and `user-invocable`. Keep review/QA agent descriptions scoped to "invoked by the `<skill>` skill" so the skill remains the cross-agent trigger owner.

The native project plugin also exposes phase-planner and
implementation-worker Copilot profiles. They use capability-class language
instead of hard-coded model names because available Copilot model identifiers
vary by environment.

## Antigravity

The Antigravity CLI (`agy`) installs this whole marketplace from the repository URL:

```bash
agy plugin install https://github.com/neuromechanist/research-skills
```

It reads `.claude-plugin/marketplace.json`, converts each Claude plugin, and installs all eight; running it again replaces the installed copies, which is the update path.
`agy` keeps its catalog list server-side and accepts no third-party catalog, so `name@marketplace` installs do not work.
No native `.antigravity-plugin/plugin.json` ships, on purpose: a native manifest skips the conversion and would drop the commands.

What the conversion keeps and drops:

- Skills load unchanged and are invoked as `/<skill-name>`.
- Commands become skills named `project-cmd-<name>`, such as `project-cmd-epic-dev`.
- Plugin agents are copied but never loaded, because the Claude agent frontmatter (`tools` as a string, `model: opus`) is invalid in `agy`.
  Each plugin with agents ships native templates in `antigravity/agents/`; install them with the project plugin's script:

  ```bash
  ~/.gemini/config/plugins/project/scripts/project-install-agy-agents --scope user
  ```

- On `agy` 1.6.1+, native `invoke_subagent` accepts exact model-and-effort display names in `Model` (such as `Gemini Helium (High)`, `Gemini Neon (Medium)`, `Gemini Carbon (High)`), overriding a custom agent's default `pro` tier, and interactive `agy` sessions self-pace manager ticks with `schedule`.
  Cross-platform workers, headless ticks, and enforced read-only (`--mode plan` plus an allow-list) or `--json-schema` runs keep the headless `agy -p --model <base id> --effort <level>` recipe;
  both recipes live in the project plugin's `model-router/references/antigravity-dispatch.md`.
- `agy` has no installable Language Server Protocol (LSP) plugin surface; code intelligence comes from its built-in search or a Model Context Protocol (MCP) server.

## Model routing

Every lead role defaults to the lead tier: Claude Opus at `xhigh`, Codex Sol (`gpt-6.2-sol`), and Antigravity Neon (`gemini-4-neon`) at `xhigh`.
That covers project initiation, architecture, planning, observation, supervision, and synthesis.
The frontier tier, Claude Fable and Codex Astra (`gpt-6.3-astra`) at `high` or `xhigh`, and Antigravity Carbon (`gemini-4-carbon`) at `high`, is opt-in: use it only when the user explicitly asks for it, or for long-horizon jobs or planning the user names.
The session driver and the phase planner are also the lead tier, at `xhigh`.
The loop manager is mechanical and is not the lead: it runs on the manager tier, Opus, Sol, or Neon at `medium`.
Hard implementation goes to Opus, Sol, or Neon at `high`.
Straightforward implementation from an approved plan, including computer use, goes to Opus `medium`, Codex Terra (`gpt-6.1-terra`) `high`, or Antigravity Helium (`gemini-helium`) `high`.
PR review runs on Opus `medium` (Sol `medium` on Codex, Neon `medium` on Antigravity).
Brute-force simple edits go to Claude Haiku or Codex Luna (`gpt-6-luna`) at `max`, or Antigravity Helium at `medium`.
Antigravity headless runs take the base model id plus a separate effort (`--model gemini-helium --effort high`, `--model gemini-4-neon --effort high`), never an effort-suffixed id; native `invoke_subagent` on `agy` 1.6.1+ takes the exact display name (`Gemini Helium (High)`).
Sonnet is retired from Claude routing (on FrontierCode 1.1, Opus at `medium` outscores Sonnet at `xhigh` for about half the cost per task), and Hydrogen is retired from Antigravity routing (replaced by Helium).
The canonical parity table, seat-routing rules, and dispatch recipes live in `project:model-router`.
Any unresolved architecture or high-risk invariant escalates back to the lead tier.
Copilot CLI and other systems keep the same tiers (lead, manager, hard, implement, review, simple) with whatever models the environment exposes.

## Agent lifecycle

All supported systems should close/remove completed one-off agents after their
reports are incorporated. Retain an agent only for a named recurring role with
a concrete next task. This avoids stale agent fleets and makes the active
workflow observable.

## Manager loops across hosts

The `project:manager-loop` skill runs one board on every host, but each host wakes the manager and asks the owner questions differently.
`plugins/project/skills/manager-loop/references/platforms.md` holds the full table; these are the verified host facts.

- Codex `request_user_input` works only in the root thread and is unavailable in `codex exec`.
  It takes one to three short questions with two or three choices each.
  It appears only when it is listed for the session, in Plan collaboration mode or through the off-by-default `default_mode_request_user_input` feature; otherwise Codex asks in plain text.
- `codex queue --thread <id> --message <text> --resume` queues a message into an existing Codex session, so a scheduler can send "run one manager tick" into an interactive manager.
- Under `-s workspace-write`, a Codex worker in a linked git worktree cannot commit or reach the network.
  Pass `-c 'sandbox_workspace_write.writable_roots=["<main repo>/.git/worktrees/<name>"]'` and `-c sandbox_workspace_write.network_access=true` at launch to allow both.
- On Claude Code, ScheduleWakeup ends each self-paced `/loop` tick, `stop: true` ends the loop, and delays run from 60 to 3600 seconds.
- Copilot CLI's `ask_user` question form can be disabled with `--no-ask-user`.
  This comes from GitHub's changelog; verify it on the installed version.

## Commands and skills with the same name

Claude Code lists a plugin command and a skill with the same name as two rows in
the `/` menu. The command wins whether it is run from the menu or loaded through
the Skill tool, so the skill row is dead weight there. When a command and a skill
share a name (the skill is the Codex and Copilot entrypoint), add
`user-invocable: false` to the skill frontmatter. Claude Code then shows only the
command, and other tools keep reading the skill unchanged.

## GitHub Markdown bodies

Semantic line breaks remain the default for prose source. Text posted to
GitHub (issue and pull-request bodies, comments, reviews, and discussions) is
the exception because GitHub renders every single newline there as a line
break: keep each paragraph and list item on one source line, separate
paragraphs with blank lines, and do not insert sentence- or clause-level
newlines inside a paragraph.

## Sources

- OpenAI Codex AGENTS.md guide: https://developers.openai.com/codex/guides/agents-md
- OpenAI Codex plugin build guide: https://developers.openai.com/codex/plugins/build
- OpenAI Codex skills guide: https://developers.openai.com/codex/skills
- OpenAI Codex subagents guide: https://developers.openai.com/codex/subagents
- Anthropic Claude Code memory guide: https://code.claude.com/docs/en/memory
- Anthropic Claude Code subagents guide: https://code.claude.com/docs/en/sub-agents
- GitHub Copilot repository instructions: https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/add-custom-instructions/add-repository-instructions
- GitHub Copilot CLI user instructions: https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-custom-instructions
- GitHub Copilot CLI config directory: https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-config-dir-reference
- GitHub Copilot custom instructions support: https://docs.github.com/en/copilot/reference/custom-instructions-support
- GitHub Copilot custom agents configuration: https://docs.github.com/en/copilot/reference/custom-agents-configuration
- GitHub Copilot CLI plugin reference: https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-plugin-reference
- Cursor rules: https://docs.cursor.com/context/rules
