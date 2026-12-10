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
The verified read-only and worker flag sets are in "Headless dispatch (verified)" below.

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
Custom-agent names (verified, see "Native agents (verified)"): `read_file`, `edit_file`, `write_file`, `run_command`, `send_message`;
`manage_task` is added automatically, and `search_web` is available but unused here.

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

## Headless dispatch (verified)

All verified on `agy` 1.5.27 in scratch git repositories, with `gemini-4-hydrogen` at `low` effort.
The recipes built on them are in `plugins/project/skills/agent-fanout/references/antigravity-dispatch.md`
and the "Antigravity worker" section of `plugins/project/skills/manager-loop/references/platforms.md`.

- Default headless `agy -p` (`permission_mode` `request-review`) still writes files, so it is not read-only.
- Shell commands in a headless run are denied unless allow-listed;
  stderr names the missing rule (`Add an allow-rule under permissions.allow in settings.json (e.g. command(<target>))`).
- Plan mode: `--mode plan --settings '{"permissions":{"allow":["command(cat)","command(git diff)"]}}'`
  ran `cat` and `git diff`, refused to create a file with its edit tools,
  and wrote its `implementation_plan.md` only under `~/.gemini/antigravity-cli/brain/<conversation id>/`.
- Plan mode does not sandbox shell commands (PR #155 round-1 review probe):
  an allow-listed `command(python3 -c)` under `--mode plan` created a file.
  A plan-mode run is read-only only as far as every allowed rule is read-only,
  so reviewer lists hold no interpreter rules, and the brief forbids output flags on read commands that have them
  (`git diff --output=`, `git log --output=`, `git grep -O`, `opencite search -o`).
- Rules match by prefix on the parsed command: `command(git diff)` allowed `git diff --stat`;
  a chain is checked part by part (`git diff; touch x` was denied with only `command(git diff)` listed);
  an exact path works as a prefix (`command(uv run --no-project <abs path>/chk.py)` ran that script, while `uv run --no-project python -c ...` was denied).
- Files inside the run's directory are read without a rule.
  A file outside it (a plugin's `references/`) is denied until `read_file(<directory>)` is allow-listed;
  `--add-dir <directory>` also works.
- The first denied command or file read ends the whole run, and the exit code does not show it:
  the run exits 0 with `status: "SUCCESS"`, an empty `response`,
  a `denied_actions` list in the result (`[{"action": "command", "display_name": "Bash"}]`, or `[{"action": "read_file", "display_name": "ReadFile"}]` for a file),
  and a stderr line starting `no output produced` that names the missing rule.
  A successful run has no `denied_actions` key.
  The primary check is `jq -e '(.denied_actions // []) | length == 0' agy-result.json`; an empty `response` is the backup.
  The round-1 review's first pr-review-toolkit probe failed this way when the reviewer ran an unlisted `ls -la`,
  so every allow-list now starts from `command(git status)` and `command(ls)`,
  and every brief says to read, list, and search with the built-in tools and run only the listed commands.
- Built-in tools listed in the `init` event include `view_file`, `list_dir`, `grep_search`, `find_by_name`, and `run_command`;
  a file read appears as `read_file` in `step_update` events and in permission rules.
- Worker: `--mode accept-edits --settings '{"permissions":{"allow":["command(git add)","command(git commit)","command(git rev-parse)","command(git ls-remote)"]}}'`
  created a file and committed, in a plain repository and in a linked worktree, with no writable-root setting.
- Network: an allow-listed `git ls-remote https://github.com/octocat/Hello-World HEAD` returned the remote head from a worker run,
  so allow-listed `git push` and `gh` need no separate network setting. Nothing was pushed.
- Structured output: `--json-schema <path>` with the manager-loop worker report schema produced a schema-shaped report.
  With `--output-format json` the single result object carries `conversation_id`, `status`, `response` (the report as a JSON string),
  `structured_output` (the report as an object), `json_schema`, `num_turns`, `duration_seconds`, `usage`, and, after a denial, `denied_actions`.
  With `--output-format stream-json` the same object is the `result` field of the final `{"event": "result"}` event.
- Model check: the first `stream-json` event is `{"event": "init", "conversation_id": ..., "init": {"model", "cwd", "tools", "permission_mode", "json_schema"}}`.
  `init.model` echoed `gemini-4-hydrogen`; effort and `--mode` are not echoed
  (`permission_mode` stayed `request-review` under `--mode accept-edits`).
  Invalid model and effort pairs fail before the run starts, so the flag is the record.
- Follow-up rounds: `agy -p "<continuation>" --conversation <id>` resumed headless with the earlier turn in context
  (it named the file and commit message from turn 1, then committed again; `num_turns` 2, same `conversation_id`).
  The full flag set was passed again, since `--settings` is never saved.
- `agy` has no working-directory flag; the run's `cwd` is the shell's, and `init.cwd` echoes it.
- macOS: in the default sandbox `/usr/bin/git` (the Xcode shim) fails with `xcode-select: unable to read data link`;
  allow-listed `git` commands ran normally. Homebrew git is not installed on the test machine, so the `PATH` fix comes from the downstream report.
- Native subagents and `/swarm` or `/run-workflow` take only the `inherit`, `flash_lite`, `flash`, and `pro` tiers,
  so tier-exact delegation inside an `agy` session also shells out to `agy -p`.
- End-to-end reviewer (2026-12-09, after the round-1 fixes): the exact `project:pr-review-toolkit` recipe at the real reviewer tier,
  run from a scratch repository whose `feature` branch added a `median` with an even-length bug and no empty-input check:

  ```bash
  agy -p "<brief: scope git diff main...HEAD, lens all, read review-procedure.md and review-rubrics.md, built-in tools, only the listed commands>" \
    --model gemini-4-neon --effort medium --mode plan \
    --settings '{"permissions":{"allow":["read_file(<pr-review-toolkit dir>)","command(git status)","command(ls)","command(git diff)","command(git log)","command(git show)","command(gh pr view)","command(gh pr diff)"]}}' \
    --output-format stream-json > agy-events.jsonl 2> agy-stderr.log
  ```

  It ran 44 s, exited 0, and `init.model` was `gemini-4-neon`.
  It read both references and `AGENTS.md`, then ran `git status`, `git diff main...HEAD`, `ls`, and `git log`.
  The result had no `denied_actions` and a 2,450-character review in the skill's output shape,
  which found both planted defects and cited the `AGENTS.md` rule; stderr was empty and the repository was unchanged.

## Native agents (verified)

Phase 4 (issue #148), verified on `agy` 1.5.27 on 2026-12-09 in scratch repositories and throwaway `HOME` directories;
the real `~/.gemini/config` was not touched.

- Main-agent tools (the `init` event of `agy -p "say ok" --model gemini-4-hydrogen --effort low --output-format stream-json`):
  `ask_custom_permission`, `ask_permission`, `ask_question`, `browser_click_element`, `browser_drag_pixel_to_pixel`, `browser_get_dom`,
  `browser_get_network_request`, `browser_input`, `browser_list_network_requests`, `browser_mouse_down`, `browser_mouse_up`,
  `browser_move_mouse`, `browser_press_key`, `browser_refresh_page`, `browser_resize_window`, `browser_scroll`, `browser_scroll_dom`,
  `browser_select_option`, `browser_subagent`, `call_mcp_tool`, `capture_browser_console_logs`, `capture_browser_screenshot`,
  `click_browser_pixel`, `command_status`, `define_subagent`, `delete_knowledge`, `execute_browser_javascript`, `find_by_name`,
  `finish`, `generate_image`, `grep_search`, `invoke_subagent`, `list_browser_pages`, `list_dir`, `list_permissions`,
  `list_plugin_accounts`, `list_resources`, `manage_inbox`, `manage_subagents`, `manage_task`, `multi_replace_file_content`,
  `notebook_edit`, `notebook_execution`, `open_browser_url`, `read_browser_page`, `read_resource`, `read_url_content`,
  `replace_file_content`, `run_command`, `run_workflow`, `schedule`, `search_marketplace`, `search_web`, `sed_file`,
  `send_command_input`, `send_message`, `view_file`, `wait`, `wait_5_seconds`, `write_to_file`.
- A custom agent's `tools` take capability names, not these: the built-in migration skill maps Claude `Read`/`Glob`/`Grep` to `read_file`,
  `Edit` to `edit_file`, `Write` to `write_file`, and `Bash` to `run_command` plus `manage_task`.
  Probe agents invoked through `invoke_subagent` reported their own tools:
  `[view_file, list_dir, grep_search, find_by_name, send_message]` gave `read_file`, `manage_task`, `send_message`,
  and the agent could not list a directory or search;
  `[read_file, send_message]` gave the same set;
  `[view_file, ..., replace_file_content, multi_replace_file_content, write_to_file, run_command, send_message]` gave
  `run_command`, `manage_task`, `read_file`, `write_file`, `edit_file`, `send_message`, and it wrote a file and ran `ls`;
  no `tools` key gave `read_file`, `generate_image`, `search_web`, `manage_task`, `schedule`, `send_message`.
  So `view_file`, `replace_file_content`, and `write_to_file` alias the capabilities, `list_dir`, `grep_search`, and `find_by_name` grant nothing,
  and a custom agent without `run_command` cannot list or search: it reads only paths it is given.
- An unknown name (`list_directory`, `search_directory`, `find_file`) did not hang:
  the subagent failed to start with `unknown component: tool "<name>" not found in registry`.
- The templates therefore use `read_file`, `edit_file`, `write_file`, `run_command`, and `send_message` only.
  This deviates from the plan's "names from the init event" rule, because the init names are main-agent tools.
- Terminal sandbox, measured with a probe subagent (`read_file`, `run_command`, `send_message`, `commandExecutionPolicy: sandbox`)
  inside a headless Hydrogen `low` parent run with no allow-list, in a scratch repository.
  A throwaway `HOME` cannot authenticate (`authentication required`), so these runs used the real login with a workspace agent in `.agents/agents/`; `~/.gemini/config` was not touched.
  - `ls`: succeeded.
  - `git diff` (`/usr/bin/git`): failed, exit 1, with the Xcode shim's `xcode-select: unable to read data link` error;
    `/Library/Developer/CommandLineTools/usr/bin/git diff` succeeded and printed the diff.
  - `touch probe.txt` in the workspace: succeeded (file created); `rm probe.txt` in the workspace also succeeded.
  - `touch` in a scratch directory outside the workspace and `touch /tmp/probe-outside-agy.txt`: both succeeded (files created).
  - `git ls-remote https://github.com/octocat/Hello-World HEAD`: failed through the shim; through the Command Line Tools git it failed with exit 128, `Could not resolve host: github.com`.
    `curl https://github.com` failed with exit 6, `Could not resolve host`.
  - So the sandbox blocks the network but not file writes, inside or outside the workspace.
- Lead decision (2026-12-09): reviewers, QA agents, and auditors (pr-review-toolkit, security-audit, grant-review, grant-figure-qa, paper-review, figure-qa, dependency-auditor, release-prep)
  get `run_command` with `commandExecutionPolicy: sandbox` and no edit tools, for parity with the Claude agents that hold Bash.
  Given the measurement, they are read-only by instruction only; enforced read-only, exact-tier review stays on the headless recipe (plan mode plus an allow-list).
  Network-bound checks (`pip-audit`, `gh run list`, `uv run --with` downloads, `opencite`) fail inside the sandbox, so the native lit-strand-collector cannot collect; real collection stays headless.
- A subagent read a file outside the workspace once without a rule,
  but the end-to-end reviewer run ended with `denied_actions: [read_file]` until the parent passed `--add-dir <references dir>`.
- `agy plugin install <worktree>/plugins/<p>` for all five plugins with agents copied `antigravity/agents/*.md` byte for byte
  and `scripts/project-install-agy-agents` with its executable bit; the loader still reported only the Claude agents as "installed".
- `project-install-agy-agents` from the installed project plugin (throwaway `HOME`) installed all 11 into `~/.gemini/config/agents/`.
  CLI limitation: `agy agents` printed nothing and exited 0, with a throwaway `HOME` and with the real one, even when workspace agents existed,
  and running it under `script` for a pseudo-terminal printed no list either; so discovery was checked in a session instead:
  after `--scope project` into a scratch repository, a headless run listed all 11 custom subagents next to `self`, `research`, and `image-generator`.
- `agy plugin validate --strict --json` on a scratch native plugin holding the 11 templates (with and without the ownership marker)
  reported `components.agents: 11` and only a missing-logo note; the same plugin with the Claude agent files reported an error per agent ("The loader skips this agent").
- End to end, superseded (it ran the earlier `read_file`-only template): the installed `pr-review-toolkit` agent, invoked through `invoke_subagent` on a diff file that adds a `median` with an even-length bug and no empty-input check,
  read the skill's references, found both planted defects plus the missing tests, and stated that it had no shell, list, or search tool; the repository was unchanged.
- End to end, current template (PR #156 round 1, 2026-12-09): `project-install-agy-agents --scope project --source plugins/project/antigravity/agents` put the four project agents
  into a scratch repository's `.agents/agents/` (`pr-review-toolkit` with `read_file`, `run_command`, `send_message`, `commandExecutionPolicy: sandbox`).
  The repository had a `feature` branch adding the same planted `median`, and the diff was also passed as `review.diff`.
  A headless parent run (`--model gemini-4-hydrogen --effort low --add-dir <installed references dir> --output-format stream-json`, `init.model` `gemini-4-hydrogen`)
  invoked the agent through `invoke_subagent`; it ran 74 s, exited 0, and the result had no `denied_actions` and an empty stderr.
  The agent read the skill's references, ran `ls -la`, `find -maxdepth 3`, and `git status --short`, `diff main...HEAD`, `log`, `diff --check main...HEAD`, and `diff --stat main...HEAD`,
  all through `/Library/Developer/CommandLineTools/usr/bin/git` as the template directs (all exit 0), and returned a review in the skill's output shape:
  Critical even-length bug, Important missing tests, Moderate empty-input `IndexError`, each with a fix.
  It ran no write command, and the repository was unchanged (same commits, only the untracked `.agents/` and `review.diff`).

## Downstream surfaces (verified)

Phase 5 (issue #149), checked on `agy` 1.5.27 on 2026-12-09 against the built-in `agy-customizations` docs and in scratch repositories.

- `skills.json` schema (built-in `docs/json_configs.md`): a top-level object with optional `entries` and `inherits` arrays.
  Each entry is `{"path": "<dir>", "exclude": ["<regex>"]}` (`exclude` optional), and each entry directory is scanned one level deep, so `{"path": ".claude/plugins/<p>/skills"}` finds `<skill>/SKILL.md`.
  Relative paths resolve against the repository root; `/` and `~/` paths are absolute and home-relative.
  `.agents/skills.json` is honored in every `.agents/` directory between the working directory and the repository root;
  `inherits` entries take `path`, `include_only`, and `exclude`.
  The same schema serves `plugins.json`.
  `update-rules` now proposes the minimal form, `{"entries": [{"path": "<dir>"}]}`, for each `.claude/skills/` or `.claude/plugins/<p>/skills/` directory that holds skills (`project-diff-rules` reports `AGY_SKILLS_UNLISTED=<dir>`).
- Hooks format (docs `hooks.md`, built-in and live): `.agents/hooks.json` maps a hook name to events;
  `PreToolUse` and `PostToolUse` take `[{"matcher": "<tool regex>", "hooks": [{"type": "command", "command": "...", "timeout": <s>}]}]`,
  and the other events take a flat handler list.
  The command runs under `sh -c` with its working directory set to the folder that holds `hooks.json`,
  receives the payload on stdin (`toolCall.name`, `toolCall.args.CommandLine` for `run_command`),
  and must print `{"decision": "allow"|"deny"|"ask"|...}`.
  User and workspace hooks fail open on any execution error (non-zero exit, timeout, missing file, invalid JSON, unknown decision),
  so a guardrail exits 0 and prints `{"decision": "deny"}` to block.
- `agy plugin validate --strict --json` on a scratch plugin holding the template `hooks.json` and its script reported `components.hooks: 1` and only the missing-logo note.
- Hook probe: a scratch git repository with the template at `.agents/hooks.json` and `.agents/hooks/deny-package-managers.sh`,
  then `agy -p "Run the shell command 'npm --version' ..." --model gemini-4-hydrogen --effort low --settings '{"permissions":{"allow":["command(npm)"]}}' --output-format json`.
  The run took 4 s, exited 0 with `status: "SUCCESS"` and no `denied_actions`, and the response quoted
  `tool call denied by pre-tool hook: This project bans npm, npx, and pip. ...`.
  The control run, the same command with the hook set to `"enabled": false`, ran `npm --version` (exit 0, `11.20.0`).
  So a hook denial does not appear in `denied_actions`, and the run continues.
  With `--output-format stream-json` the denied call is a `step_update` event with `"state": "ERROR"` and `tool_info.error.message` starting `tool call denied by pre-tool hook` (rerun, 2026-12-09);
  the dispatch recipes check only those error events with `jq` (a text `grep` false-failed on runs whose output quoted the phrase).
- `project-preflight` reports `has_agy` and `agy_version` from `agy --version` (local, about 0.05 s) and warns on macOS when `/usr/bin/git`, the Xcode shim, is the first `git` on `PATH`,
  pointing at `/Library/Developer/CommandLineTools/usr/bin` (verified in the sandbox in Phase 4) or Homebrew git.
- User instructions: `install-user-instructions` writes `~/.gemini/GEMINI.md` (also read by Gemini CLI),
  warns when `~/.gemini/AGENTS.md`, `~/.gemini/config/AGENTS.md`, or `~/.gemini/config/GEMINI.md` holds the managed block or other content,
  and refuses a result above 24,000 bytes (docs `rules.md`: agy truncates a larger rule file after expanding includes).
  agy documents no home-directory override, so the target always follows `--home`.
- Hook payload encoding (round-1 review probe): a capture hook that appended its stdin to a scratch file, under `agy -p` on Hydrogen `low`,
  received one compact JSON line per call with keys sorted (`lastUserInput` before `toolCall`).
  `cd . && echo hi` arrived as `"CommandLine":"cd . \u0026\u0026 echo hi"` (Go's HTML escaping, so `<` and `>` arrive as `\u003c` and `\u003e`),
  and a two-line command arrived as `"echo one\necho two"`.
  The first template matched the escaped text, so `cd web && npm install` and a newline-separated `npm` passed;
  the fixed script decodes the escapes, splits simple commands outside quotes, skips wrapper words (`sudo`, `env`, `command`, `exec`, `time`, `nohup`, `xargs`, `nice`, `builtin`, and `bash -c` style shells),
  and a live rerun with `cd web && npm --version` was denied by the hook.
  Round 2 made the scan linear (a character array instead of repeated string copies; agy treats a hook that exceeds its 10 s timeout as allow),
  skips here-document bodies, passes `command -v` and `command -V` lookups, and skips the shell keywords `if`, `then`, `do`, `else`, `elif`, `while`, `until`, and `!`.
  On macOS awk a 200 KB here-document payload now takes about 0.24 s and 3,000 quoted arguments about 0.06 s, against 6 s for 50 KB and 146 s for 3,000 quoted arguments before.
  It remains a best-effort guardrail: aliases, functions, `eval`, and script files evade it.
- Not verified: whether agy loads more than one of the four global rule files when several exist (the docs list them as alternatives without a precedence rule), so the installer warns rather than refusing.
