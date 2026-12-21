# Antigravity Dispatch: Native Subagents and Headless `agy` Runs

The Antigravity command-line interface (CLI), `agy`, installs this marketplace by converting the Claude plugins,
and the conversion exposes skills only: the bundled reviewer, QA, and worker agents are dropped.
Starting with `agy` 1.6.1, there are **two** exact-tier dispatch paths on Antigravity:

1. **Native in-session subagents (`invoke_subagent`):** Inside an interactive `agy` session, `invoke_subagent` now accepts exact model-and-effort display names in `Model` (for example `"Gemini Helium (High)"`, `"Gemini Neon (Medium)"`, `"Gemini Carbon (High)"`), runs asynchronously with reactive wakeups, supports follow-up turns via `send_message`, and supports isolated workspaces (`branch` or `share`).
2. **Headless `agy -p` processes:** Used for cross-platform dispatch (from Claude Code or Codex to an Antigravity slot), headless cron/launchd ticks, enforced read-only reviews (`--mode plan` plus a read-only allow-list), and strict `--json-schema` output.

Recorded against `agy` 1.6.1; re-check the flags with `agy --help` and model names with `agy models` after an upgrade.

## Model and effort mapping

Always pass the base id with a separate `--effort` to headless `agy -p` (never an effort-suffixed id, which conflicts with `--effort`).
For native `invoke_subagent`, pass the exact display name in `Model`.

| Tier | Headless `agy -p` flags | Native `invoke_subagent` `Model` |
| --- | --- | --- |
| reviewer and QA | `--model gemini-4-neon --effort medium` | `Gemini Neon (Medium)` |
| implement | `--model gemini-helium --effort high` | `Gemini Helium (High)` |
| hard | `--model gemini-4-neon --effort high` | `Gemini Neon (High)` |
| simple | `--model gemini-helium --effort medium` | `Gemini Helium (Medium)` |
| manager | `--model gemini-4-neon --effort medium` | `Gemini Neon (Medium)` |
| lead | `--model gemini-4-neon --effort xhigh` | `Gemini Neon (XHigh)` |
| frontier, opt-in only | `--model gemini-4-carbon --effort high` | `Gemini Carbon (High)` |

Note: `/run-workflow` still takes only the generic tiers (`inherit`, `flash_lite`, `flash`, `pro`), so it is not used for tier-exact work.
`/swarm` accepts explicit model names when the user explicitly invokes `/swarm`.

## Path A: Native in-session subagents (`invoke_subagent`, `agy` 1.6.1+)

Use this path when the session driver or manager itself is an interactive `agy` session and the task does not require enforced `--mode plan` command allow-lists or `--json-schema`.

### Parameters

- `TypeName`:
  - `"self"` for implementer workers that need full file-edit and shell tools.
  - `"research"` for read-only scouts, explorers, and local code/document reviewers (read-only tools only — no shell or network access).
  - An installed native agent name (such as `"pr-review-toolkit"`, `"security-audit"`, `"grant-review"`, `"paper-review"`, `"figure-qa"`) when installed via `project-install-agy-agents`; passing `Model` overrides the template's default `pro` tier with the exact model and effort.
- `Role`: short 2-5 word role title (`impl-S3`, `code-reviewer`, `scout-auth`).
- `Model`: exact display name from the table above (for example `"Gemini Helium (High)"`).
- `Workspace`: `"inherit"` for read-only agents or when the brief names an explicit git worktree path; `"branch"` or `"share"` for isolated parallel edits.
  **Warning:** `manage_subagents(Action="kill")` deletes `branch` and `share` workspaces, so integrate, commit, and push edits before killing a worker.
- `Prompt`: the full brief (shared context, scope, gates, and report contract).

### Lifecycle, verification, and self-pacing

- **Reactive wakeup:** `invoke_subagent` runs in the background and delivers messages to the parent automatically. Do not poll in a loop.
- **Model verification:** Confirm the exact model and effort from the subagent's own transcript at `~/.gemini/antigravity-cli/brain/<conversationId>/.system_generated/logs/transcript.jsonl` (`PLANNER_RESPONSE` entries record `"model": "<base id>-<effort>"`, matching the tier's base id and effort). Record the `conversationId`, model, and effort on the board's Agents row.
- **Follow-up rounds:** Continue a live subagent with `send_message(Recipient="<conversationId>", Message="...")` instead of respawning; it preserves context.
- **Cleanup:** Close finished one-off subagents with `manage_subagents(Action="kill", ConversationIds=["<conversationId>"])` after harvesting their reports and landing any edits.
- **Self-paced manager ticks (`schedule`):** An interactive `agy` manager paces itself without an external cron using `schedule(DurationSeconds=1800, TimerCondition="any", Prompt="Run one manager tick.")` (or `3600` when waiting on people). `TimerCondition="any"` cancels the timer early when any subagent messages back, matching Claude Code's reactive wakeup behavior. On `done` or `paused`, cancel any active schedule with `manage_task(Action="kill", TaskId=...)`.

## Path B: Headless `agy -p` runs

Use this path when:
- a Claude Code or Codex lead/manager dispatches work to an Antigravity slot;
- a scheduler (cron, launchd, systemd) runs a headless `agy` manager tick;
- a reviewer or QA run needs **enforced** read-only isolation (`--mode plan` plus an explicit read-only allow-list); or
- the caller requires `--json-schema` structured output (such as a `manager-loop` card report).

### Command shape

`agy` has no working-directory flag, so run it from the directory the agent works in (its `cwd` is echoed in the first event):

```bash
cd <dir> && agy -p "<brief>" --model <base id> --effort <level> \
  --mode <plan | accept-edits> \
  --settings '{"permissions":{"allow":["command(<prefix>)", "..."]}}' \
  --json-schema <schema path> --output-format stream-json \
  > <evidence>/agy-events.jsonl 2> <evidence>/agy-stderr.log
jq -c 'select(.event == "result") | .result' <evidence>/agy-events.jsonl > <evidence>/agy-result.json
jq -e '((.denied_actions // []) | length == 0) and (.response | length > 0)' <evidence>/agy-result.json
jq -e -s 'all(.[]; (.event == "step_update" and .step_update.state == "ERROR" and ((.step_update.tool_info.error.message // "") | startswith("tool call denied by pre-tool hook"))) | not)' <evidence>/agy-events.jsonl > /dev/null
```

The last two lines are the success check; see "Failed runs" below.
`--json-schema` is optional; use it whenever the caller has a report schema.
`--output-format json` prints only the result object, without the events, when the model check below is not needed.

### Model check (headless)

Confirm the model from the run itself, not from the command line:
the first `stream-json` event is `{"event": "init", "conversation_id": ..., "init": {"model": ..., "cwd": ..., "permission_mode": ...}}`.
`init.model` must be the tier's base id (`gemini-4-neon`, `gemini-helium`, or `gemini-4-carbon`) and `init.cwd` the intended directory; anything else, stop the run and dispatch again.
Effort and `--mode` are not echoed: an invalid model and effort pair exits with an error before the run starts, so the flag is the record.
Write the conversation id, model, and effort wherever the caller tracks agents (the board's Agents row in `project:manager-loop`).

### Modes and the allow-list

- The default headless mode is not read-only: it writes files.
  Shell commands are denied unless allow-listed, and stderr names the missing `command(...)` rule.
- A reviewer or QA agent runs with `--mode plan`, which is mandatory for every headless read-only run.
  Plan mode blocks the agent's own edit tools and writes only its `implementation_plan.md`, under `~/.gemini/antigravity-cli/brain/<conversation id>/`.
  It does not sandbox shell commands: an allow-listed command runs unsandboxed, so `command(python3 -c)` under plan mode created a file.
  A plan-mode run is read-only only as far as every allowed rule is read-only.
- An editor or worker runs with `--mode accept-edits`, which lets it write files.
- `--settings` takes a JSON object of `settings.json` keys for this run only (never saved).
  Its `permissions.allow` list names the shell commands the run may execute, each as `command(<prefix>)`.
  The match is by prefix on the parsed command: `command(git diff)` allows `git diff --stat main...HEAD`,
  a chain is checked part by part (`git diff; touch x` was denied with only `command(git diff)` listed),
  and an exact path works as a prefix (`command(uv run --no-project <abs path>/check.py)` ran that script, while `uv run --no-project python -c ...` was denied).
- Files inside the run's directory need no rule, but a file outside it (a skill's `references/` in the plugin install) is denied until the list has `read_file(<directory>)`, which also matches by prefix.
  Put the skill directory there whenever the brief tells the agent to read the skill's references.
- The first denied command ends the whole run (see "Failed runs"), so the allow-list must cover every command the brief lets the agent run, and the brief must keep the agent off every other command.
  Every brief says: read, list, and search files with the built-in tools (`view_file`, `list_dir`, `grep_search`, `find_by_name`), and run only the listed commands, one at a time, without pipes, chains, redirection, or output flags.
- Every allow-list starts from the read baseline `command(git status)` and `command(ls)`.
  Leave out `find` (`-delete`, `-exec`) and `rg` (`--pre` runs a program); the built-in tools cover them.
  When a procedure uses a shell loop, a pipe, or `find`, the brief tells the agent to do that step with the built-in tools or one listed command at a time.
- A reviewer adds read commands only, such as `command(git diff)`, `command(git log)`, `command(git show)`, `command(gh pr view)`, and `command(gh pr diff)`.
  Never a bare `command(git)` or `command(gh)`, which would also allow `git push` and `gh pr merge`, and never an interpreter rule (`command(python3 -c)`, `command(uv run)`), which runs any code.
  Some read commands still have write or execute flags: `git diff --output=<file>`, `git log --output=<file>`, `git grep -O<program>`, and `opencite search -o <file>`.
  The brief's "no output flags" line covers them; that residual surface is the reason no secret-bearing or irreversible command belongs in a reviewer's list.
- A QA agent adds its check scripts by exact path, with the exact `uv run --with ...` prefix the procedure uses, never a bare `uv run`.
- A worker adds its card's gate commands and the `git` and `gh` subcommands it needs (`command(git add)`, `command(git commit)`, `command(git push)`, `command(gh pr create)`).
- Network commands work when allow-listed: an allow-listed `git ls-remote https://...` reached a public remote from a worker run, so `git push` and `gh` need no separate network setting (unlike Codex `network_access`).
- A worker in a linked git worktree commits with the same flags; no extra writable-root setting is needed (unlike Codex).
- Use `--dangerously-skip-permissions` only when a worker's gate needs more than an allow-list can name; then the preamble's rules are the only barrier, as with Codex `danger-full-access`.

### Structured report

`--json-schema <path or inline JSON>` enforces the final message, the way Codex `--output-schema` does.
The result object (the whole `--output-format json` output, or the `result` field of the final `stream-json` event) carries:
`conversation_id`, `status`, `response`, `structured_output`, `num_turns`, `duration_seconds`, `usage`, and, after a denial, `denied_actions`.
Read the report from `structured_output`, the schema-shaped object; `response` holds the same JSON as a string.

### Failed runs

The first denied command or file read ends the whole run, and the exit code does not show it:
the run exits 0 with `status: "SUCCESS"`, an empty `response`, a non-empty `denied_actions` list (`[{"action": "command", "display_name": "Bash"}]` for a command, `[{"action": "read_file", "display_name": "ReadFile"}]` for a file),
and a stderr line that starts `no output produced` and names the missing rule.
So the primary check is `jq -e '(.denied_actions // []) | length == 0' agy-result.json`, and an empty `response` is the backup check.
On a failure, add the rule the stderr line names if the brief needs that command, or tighten the brief if it does not, and dispatch again.

A `PreToolUse` hook denial (from a repository's `.agents/hooks.json` or a user or plugin `hooks.json`) behaves differently:
the denial is fed back to the model as a tool error, it is absent from `denied_actions`, and it does not end the run,
so the run can finish with `status: "SUCCESS"`, a non-empty `response`, and a gate that never ran.
Detect it from the event stream: the denied call is a `step_update` event with `"state": "ERROR"` and an error message that starts `tool call denied by pre-tool hook`,
which the last `jq` line in the command shape catches (it reads only those error events, so tool output or model text that quotes the phrase does not trip it, and a missing or unreadable event file fails the check); with `--output-format json` there is no event stream, so check the gate results in `structured_output` instead.
A hook-denied gate is a failed run: run the gate another way the hook allows (for example `bun` instead of `npm`), or ask the owner whether the hook should change.

### Follow-up rounds (headless)

`agy -p "<continuation>" --conversation <conversation id>` resumes the same conversation headless, with its earlier turns in context.
Pass the full flag set again (model, effort, mode, settings, schema), because `--settings` is never saved.
A new run with the continuation line and the decided findings works too, when the old conversation is gone or polluted.

### Questions

A headless run cannot prompt anyone.
The brief tells the agent to put open questions in its report (the worker schema's `questions` field), and the caller records them where its owner sees them (the board in `project:manager-loop`).
Only an interactive `agy` session has the `ask_question` tool.

## Native agents

The plugins ship native agent templates in `antigravity/agents/<name>.md`, one per Claude agent.
`agy plugin install` copies them but does not load them,
so install them with `<project plugin root>/scripts/project-install-agy-agents`
(user scope `~/.gemini/config/agents/` by default, `--scope project` for `.agents/agents/`, `--dry-run` to preview).
It marks each file it writes and never overwrites an unmarked file without `--force`; rerun it after `agy plugin install` updates the plugins.
A marked file is overwritten on every rerun, so delete its marker line to keep local edits.
`agy` identifies an agent by its frontmatter `name`, so an unmarked agent with the same name in another file or in `<name>/agent.md` is skipped as `skipped-conflict`, even with `--force`, until the user removes or renames one of them;
when a marked copy of that agent from an earlier run sits at the destination, the installer removes it and reports `removed-stale`, so two agents with one name never coexist.
A destination that exists but is not a regular file stops the run before anything is written.
Exit codes: 0 when every agent was installed, updated, unchanged, or skipped as unowned; 1 for an error found before anything is written; 2 for a usage error;
3 when at least one agent was skipped as a conflict, after every other agent was handled (a `--dry-run` that plans a conflict also exits 3), so treat 3 as a partial install.
Conflict detection reads every `*.md` and `*/agent.md` in the target directory once per template, O(templates x files), which is fine for the tens to hundreds of files an agents directory holds.
The installed agents serve in-session delegation through `invoke_subagent`, with these notes (verified on `agy` 1.6.1):

- By default their frontmatter sets `model: pro`, so pass `Model: "Gemini Neon (Medium)"` (or the tier's exact display name) on `invoke_subagent` whenever exact-tier pinning is needed.
- Their `tools` are capability names: `read_file`, `edit_file`, `write_file`, `run_command`, and `send_message` (`manage_task` is added automatically).
  The init-event names `view_file`, `replace_file_content`, and `write_to_file` map to the same capabilities,
  while `list_dir`, `grep_search`, and `find_by_name` grant nothing, so a custom agent lists and searches only through `run_command`.
- A name outside the registry stops the agent before it starts (`unknown component: tool ... not found in registry`).
- Reviewers, QA agents, and auditors hold `read_file`, `run_command`, and `send_message` with `commandExecutionPolicy: sandbox`, and no edit tool, like the Claude agents that hold Bash.
  The sandbox blocks the network but not file writes, so these agents are read-only by instruction only;
  enforced read-only review stays on the headless recipe (plan mode plus a read-only allow-list).
  Network-bound checks (`pip-audit`, `gh run list`, `uv run --with` downloads, `opencite`) fail inside the sandbox and are reported as not run.
- Reading a plugin's `references/` from a headless parent run needs `--add-dir <references dir>`; an interactive session asks instead.

## Review panels

One reviewer per dispatch by default.
A panel runs only when the caller asks for one: at most three read-only reviewers in parallel, one per brief (for `project:pr-review-toolkit`, the risk groups of `review-panel-protocol.md`), each accounted for in the synthesis.

## macOS git caveat

On macOS, `/usr/bin/git` is the Xcode shim, and it fails inside the `agy` sandbox (`xcode-select: unable to read data link`).
Allow-listed `git` commands run normally, so keep every `git` call the brief needs in the allow-list.
For `git` that the sandbox itself runs, put Homebrew git ahead of `/usr/bin` on `PATH`.
