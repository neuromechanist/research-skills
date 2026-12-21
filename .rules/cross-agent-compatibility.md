# Cross-Agent Compatibility

Every marketplace or plugin update must consider all supported surfaces:
Claude Code, Codex, GitHub Copilot CLI, and the Antigravity CLI (`agy`). Do not update one surface's
manifest, skill, command, agent, documentation, or version without checking the
equivalent surfaces and either updating them or documenting why they do not
apply.

## Manifests

- Keep the top-level marketplace manifests in sync:
  `.claude-plugin/marketplace.json`, `.agents/plugins/marketplace.json`, and
  `.github/plugin/marketplace.json`.
- Keep per-plugin manifests in sync where they exist:
  `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, and
  `.github/plugin/plugin.json`.
- Antigravity ships no native manifest. `agy plugin install
  https://github.com/neuromechanist/research-skills` reads
  `.claude-plugin/marketplace.json` and converts every Claude plugin, so the
  Claude manifests are the Antigravity install surface. Do not add
  `.antigravity-plugin/plugin.json`: a native manifest skips the conversion,
  and the commands (converted to `project-cmd-<name>` skills) would be lost.
- Adding a skill or another backward-compatible capability to an existing
  plugin requires a plugin minor bump across every per-plugin manifest and
  marketplace entry. Compatible fixes and updates to existing capabilities use
  a plugin patch bump. Breaking plugin changes use a major bump.
- When any marketplace entry changes, bump the top-level marketplace patch
  version in both Claude and Copilot marketplace metadata.

## Skills, Commands, And Agents

- Skills are the portable install-time artifact. Prefer shared
  `skills/*/SKILL.md` directories for capabilities that should work across all
  three tools.
- Commands are for explicit orchestration workflows. Do not reintroduce thin
  command wrappers around skills.
- Claude Code can bundle plugin agents from `agents/*.md`.
- Codex plugin installation exposes skills, not custom subagents. Codex agent
  templates belong in `agents/templates/*.toml` and must be copied to
  `.codex/agents/` or `~/.codex/agents/` before use as custom agents.
- Copilot CLI plugin manifests can expose plugin agent directories through the
  `agents` component path. Copilot custom-agent files are `.agent.md`; for this
  repo, use `agents/templates/` as the plugin `agents` path when a plugin ships
  Copilot agent templates.
- Antigravity (`agy`) plugin installation converts the Claude plugin and copies
  the whole plugin directory, but its loader skips the Claude agents
  (`tools` is a comma string and `model: opus` is not a tier).
  Native Antigravity agent templates belong in `antigravity/agents/<name>.md`,
  never under `agents/`, which Claude Code scans recursively.
  Every Claude agent in `agents/*.md` has a matching template, with
  `subagent: true`, `mainAgent: false`, a frontmatter `model` tier (`inherit`,
  `flash_lite`, `flash`, or `pro`; frontmatter tiers cannot pin a family or
  effort, while `invoke_subagent` on `agy` 1.6.1+ pins an exact family and
  effort at call time via `Model`),
  and a `tools` list of custom-agent capability names (`read_file`,
  `edit_file`, `write_file`, `run_command`, `send_message`).
  Reviewers, QA agents, and auditors get `read_file`, `run_command`, and
  `send_message` with `commandExecutionPolicy: sandbox`, never `edit_file` or
  `write_file`, matching the Claude agents that hold Bash.
  The sandbox blocks the network but not file writes, so they are read-only by
  instruction only; enforced read-only review is the headless recipe (plan mode
  plus an allow-list).
  The project plugin's `scripts/project-install-agy-agents` copies the
  templates into `~/.gemini/config/agents/` or `.agents/agents/` with an
  ownership marker; both the native `invoke_subagent` and headless `agy -p`
  recipes live in `model-router/references/antigravity-dispatch.md`.

### Cross-skill invocation

- Shared skill instructions may name sibling skills with fully qualified
  `<plugin>:<skill>` names.
- In shared `SKILL.md` files, tell the host to invoke that name through its own
  skill-invocation mechanism. Do not embed Claude, Codex, or Copilot-specific
  command/tool syntax in portable instructions; put host-specific syntax in the
  corresponding adapter.

## User-Level Instructions

- Ask which systems the user wants configured; detection is not permission to
  write every supported target.
- Claude Code: `${CLAUDE_CONFIG_DIR:-~/.claude}/CLAUDE.md`.
- Codex: `${CODEX_HOME:-~/.codex}/AGENTS.md`; detect a global
  `AGENTS.override.md` because it takes precedence.
- Copilot CLI: `${COPILOT_HOME:-~/.copilot}/copilot-instructions.md`.
- Cursor: User Rules in **Cursor Settings > Rules**. Do not invent an
  undocumented user-level file path.
- Antigravity: `~/.gemini/GEMINI.md`, shared with Gemini CLI. Warn when
  `~/.gemini/AGENTS.md`, `~/.gemini/config/AGENTS.md`, or
  `~/.gemini/config/GEMINI.md` already holds the managed block or other
  content: agy may also load it (its docs list these files as alternatives
  without a precedence rule), so keep warning rather than refusing; refuse a
  file above agy's
  24,000-byte per-file cap instead of letting agy truncate it.
- Preview every change and preserve unowned content. Keep general personal
  defaults at user scope, shared repository rules in `AGENTS.md`, and
  tool-specific project files limited to deltas so instructions are not
  repeated downstream.

## Review And QA Surfaces

- Review and QA skills own natural-language triggers and load shared
  `references/` procedures or rubrics.
- Agent shells must stay thin and fresh-context: they load the shared
  references, review only the caller-provided scope, and avoid competing with
  the skill's trigger description.
- If a fresh-context agent is not available in the current tool, the skill must
  provide an inline fallback that follows the same reference procedure.
- Antigravity: every Claude review or QA agent has a native template in the
  plugin's `antigravity/agents/`, installed by
  `scripts/project-install-agy-agents`. On `agy` 1.6.1+, in-session
  `invoke_subagent` can pin an exact family and effort via `Model` (overriding
  the template's default `pro` tier), while enforced read-only reviews,
  `--json-schema` runs, and cross-platform dispatches keep the headless
  `agy -p --model <base id> --effort <level> --mode plan` recipe with an
  allow-list in `model-router/references/antigravity-dispatch.md`, and its
  result is checked for `denied_actions`. A `PreToolUse` hook denial is fed
  back to the model, is absent from `denied_actions`, and does not end the
  run, so recipes also check the `step_update` error events (not the whole
  stream, which can quote the text) for `tool call denied by pre-tool hook`,
  or the gate results in `structured_output`. Keep both in step when a
  review skill's procedure or allowed commands change.
