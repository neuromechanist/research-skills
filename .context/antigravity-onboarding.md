# Antigravity onboarding: research and pathway

Recorded 2026-12-09 against Antigravity CLI (`agy`) 1.5.27 on macOS,
the built-in docs it ships (`~/.gemini/antigravity-cli/builtin/skills/`),
and the live pages at `https://antigravity.google/docs/*.md`.
Antigravity changes weekly (1.5.24 to 1.5.27 in the changelog alone),
so every claim below marked "verified" was run on the installed CLI;
claims marked "docs" come only from documentation and need a recheck on upgrade.
Non-binding analysis; decisions go to `.context/decisions/` once approved.

## Models and effort

Verified with `agy models` and `agy -p "/effort" --output-format json`:

| Family | Base id | Effort levels | Tier proposed by the owner |
| --- | --- | --- | --- |
| Gemini 4 Neon | `gemini-4-neon` | low, medium, high, xhigh | Opus level (lead) |
| Gemini 4 Carbon | `gemini-4-carbon` | low, medium, high | Fable level (frontier) |
| Gemini 4 Hydrogen | `gemini-4-hydrogen` | low, medium, high, xhigh | lite (Haiku or Luna level) |

Also listed: `Orchestrator (Neon|Carbon|Argon)` (planner plus executor, effort not adjustable),
and Claude Opus 5.5 and Sonnet 5.5 at low, medium, and high.
No family offers `max`, so the brute-force tier tops out at Hydrogen `xhigh`,
and the frontier tier tops out at Carbon `high`.

Stable invocation (verified):

- `--model gemini-4-neon --effort high` works: base id plus effort.
- `--model gemini-4-neon-high` works: suffixed id alone.
- `--model gemini-4-neon-medium --effort high` fails: suffix and flag conflict.
- `--model "Gemini 4 Neon" --effort low` fails: display names do not take `--effort`.
- `agy -p "<prompt>" --model gemini-4-hydrogen-low --output-format json` returned in about 4 s with
  `conversation_id`, `status`, `response`, and `usage`.

Use the base id plus `--effort` everywhere, so the effort stays a separate,
auditable field, as with Codex `-c model_reasoning_effort=`.

Headless caveats (docs): runs use cached credentials from one interactive login;
the default `permission_mode` is `request-review`, which denies approval-gated tools in `-p` runs;
`--dangerously-skip-permissions`, `--mode accept-edits|auto|plan`, and `--sandbox` change that.
Which combination gives a read-only reviewer that can still run `gh` and `git diff` is not yet verified.

## Subagents cannot pin a Gemini family

Custom agent frontmatter `model` accepts only the tiers `inherit`, `flash_lite`, `flash`, and `pro` (verified:
`opus` and `gemini-4-neon-medium` both fail with "Invalid model tier").
An `effort` field is silently ignored.
Dynamic workflows (`/run-workflow`, `agent(..., model=)`) use the same tiers (docs).
How those tiers map to Neon, Carbon, and Hydrogen is undocumented.
So the only stable way to put a card or a review on an exact family and effort is a headless
`agy -p --model <base id> --effort <level>` process, the same shape as the Codex worker.

## Plugins

Native layout (docs, verified by `agy plugin validate`):
`plugin.json` at the root or `.antigravity-plugin/plugin.json` (precedence, meant for multi-tool repositories),
then `skills/`, `agents/<name>.md` or `agents/<name>/agent.md`, `rules/AGENTS.md`, `mcp_config.json`, and `hooks.json`.
The manifest allows only these fields (anything else is silently dropped): `$schema`, `name`, `displayName`, `description`, `version`, `disabled`, `logo`, `suggestedPrompts` (up to 3), `skills`, `author`, `homepage`, `repository`, `license`, `keywords`, and `extensions`.
Plugins have no commands; skills are invoked as `/<skill-name>`.

Marketplaces (verified):
the catalog list is a server-side flag (`agy-plugin-marketplaces`) holding only
`antigravity-plugins-official` and `antigravity-plugins-partners`;
users cannot register a third-party catalog, and `name@<path or URL>` is refused.
Native catalogs use `"source": {"type": "archive", "url": ..., "sha256": ...}`;
`git`, `github`, `url`, `local`, `directory`, and `path` source types are rejected.
But `agy plugin install https://github.com/neuromechanist/research-skills` reads our
`.claude-plugin/marketplace.json`, converts, and installs all eight plugins
(source `claude-code`); running it again replaces the installed copies, which is the update path.
This is the stable install route and needs no new manifest.

Our marketplace files in the `agy` validator (verified):
none of the three `marketplace.json` files parse in `agy`
(string `source` in the Claude and Copilot files; no `url` in the Codex file).
`agy plugin install name@marketplace` documents only the Google catalogs (`antigravity-plugins-official`, `antigravity-plugins-partners`);
publishing there goes through a partner intake form.

Claude plugin conversion (verified in a throwaway `HOME`):
`agy plugin install <path or GitHub tree URL>` converts `plugins/project`:
17 skills load, and the 5 commands become skills named `project-cmd-<name>`.
It reports "4 agents installed" but copies the Claude agent files verbatim,
and the loader then skips all of them: `tools: Bash, Read, Glob, Grep` is a string, not a list,
and `model: opus` is not a tier.
Every plugin's agents have the same frontmatter, so the reviewer and QA agents
(pr-review-toolkit, security-audit, dependency-auditor, release-prep, grant-review, grant-figure-qa, paper-review, humanizer, lit-strand-collector, figure-qa, bids-validator) silently do not exist in Antigravity today.
The skills' inline fallback still runs, but without fresh context.

A Claude agent file cannot also be a valid Antigravity agent:
Claude needs `model: opus`, which Antigravity rejects.
Antigravity reads `agents/` recursively one level (`agents/<name>/agent.md`),
and Claude Code also scans subdirectories (the Copilot templates already appear as `project:templates:*`),
so native Antigravity agents cannot share `agents/` without showing up in Claude.

Tool names: the validator accepts unknown tool names such as `Bash`,
while the docs warn that an unmapped tool name can hang the subagent.
Native names: `read_file`, `edit_file`, `write_file`, `run_command`, `manage_task`, `search_web`, `send_message`.

## LSP

Neither the docs nor the validator know a Language Server Protocol (LSP) plugin component:
plugins carry only skills, agents, rules, MCP servers, hooks, and sidecars.
"Language server" in Antigravity names its own local backend, not a code-intelligence plugin.
Code intelligence comes from built-in tools (`/codesearch`) or an MCP server.
So `.rules/lsp.md` gains an Antigravity row that says there is no installable LSP surface.

## User-level instructions

Global rules (docs): `~/.gemini/AGENTS.md`, `~/.gemini/GEMINI.md`, `~/.gemini/config/AGENTS.md`, `~/.gemini/config/GEMINI.md`, or modular `~/.gemini/config/rules/*.md` with frontmatter.
Each rule file is capped at 24 KB, and always-on rules share a 20,000-token budget.

## Downstream repository feedback (nemar-cli, run in agy by the owner)

- `AGENTS.md` loads as an always-on workspace rule (24 KB cap per file); `.rules/`, `.context/`, and `.memory/` are read on demand.
- Repository-local Claude plugin skills (`.claude/plugins/<p>/skills/`) are not scanned;
  a root `.agents/skills.json` with `{"entries": [{"path": ".claude/plugins/<p>/skills"}]}` exposes them without copies.
- On macOS, `/usr/bin/git` is the Xcode shim and fails inside the agy sandbox
  (`xcode-select: unable to read data link`); Homebrew git ahead of it on `PATH` fixes it.
- `AGENTS.md` text that names Claude slash commands (`/project:epic-dev`) does not resolve in agy;
  name the skill portably instead (the installed plugin exposes `epic-dev` and `project-cmd-epic-dev`).
- `.agents/hooks.json` (`PreToolUse`, `PostToolUse`) can enforce the highest-stakes rules mechanically.
- MCP servers come from `~/.gemini/config/mcp_config.json` or a plugin `mcp_config.json`;
  `.claude/settings.local.json` is not read.

## Owner decisions (2026-12-09)

- Ladder, all platforms: the manager runs at medium, separate from the lead at `xhigh`
  (Claude Opus medium and xhigh; Codex Sol medium and xhigh; Antigravity Neon medium and xhigh).
  This changes the existing Claude and Codex routing, which put the manager on the lead tier.
- Hydrogen is the Terra-level family; the Haiku or Luna `max` brute-force tier maps to Hydrogen `medium`, below straightforward implementation on Hydrogen `high` (owner, 2026-12-09).
- Reviewers and workers dispatch headless with exact family and effort, plus native agent templates, as Codex does.
- Delivered as an epic with a marketplace minor bump; the install path covers the whole marketplace.

## Proposed pathway (stable only)

1. **Routing.** Add an Antigravity column to every tier table:
   lead and planning on Neon `xhigh`; manager on Neon `medium`; hard implementation on Neon `high`;
   review on Neon `medium`; straightforward implementation on Hydrogen `high` (Terra `high` level);
   simple brute-force edits on Hydrogen `medium` (one family, so effort separates it from straightforward work);
   frontier advisor (opt-in only) on Carbon `high`.
   Move the Claude and Codex manager to Opus and Sol `medium`.
2. **Dispatch.** Add an "Antigravity worker" and an "Antigravity manager host" recipe to
   `manager-loop/references/platforms.md`, and an Antigravity reviewer recipe to
   `pr-review-toolkit`, `agent-fanout`, and the other review skills, all as
   `agy -p --model <base id> --effort <level> --output-format json` with the conversation id
   recorded and the model confirmed from the run, mirroring the Codex recipe.
3. **Install.** Document `agy plugin install https://github.com/neuromechanist/research-skills`
   (all plugins, rerun to update) in the README, and do not ship native manifests yet:
   a native `.antigravity-plugin/plugin.json` would skip conversion and lose the commands,
   and an archive catalog cannot be registered by users anyway.
4. **Agents.** Ship Antigravity agent templates in a plugin-level `antigravity/agents/` directory
   (Claude scans only `agents/`, and the converter copies the whole plugin directory),
   and add a project script that copies them into `~/.gemini/config/agents/` or `.agents/agents/`,
   as Codex templates are copied to `~/.codex/agents/`.
   Report the converter bug upstream (owner's call).
5. **Downstream templates.** `init-project` and `update-rules`: portable skill names instead of slash commands,
   an `.agents/skills.json` when a repository keeps skills under `.claude/`,
   and an optional `.agents/hooks.json` guardrail template;
   `project-preflight`: detect the macOS git shim under agy.
6. **User instructions.** Add Antigravity (`~/.gemini/GEMINI.md`) as a target of `install-user-instructions`.
7. **Registry.** Add a `google` provider with `neon`, `carbon`, and `hydrogen` families to
   `scripts/model_registry.json`, read from `agy models` (no public model-list API used),
   so `update_model_ids.py --from-file google=<file>` keeps ids current.
8. **Rules.** Extend `.rules/cross-agent-compatibility.md`, `AGENTS.md`, and `.rules/lsp.md` with the Antigravity surface.
9. **CI.** Optional: an `agy plugin validate` job after conversion,
   only if the CLI installs in CI without sign-in (validate itself needs no credentials).

Open checks before implementing step 2:
the exact read-only flag set for a headless reviewer,
whether `--add-dir` or the worktree `cwd` is enough for a worker to commit,
and where headless runs record the model (the `init` event of `stream-json` names it).
