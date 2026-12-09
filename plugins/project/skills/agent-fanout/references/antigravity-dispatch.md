# Antigravity Dispatch: Headless `agy` Runs

The Antigravity command-line interface (CLI), `agy`, installs this marketplace by converting the Claude plugins,
and the conversion exposes skills only: the bundled reviewer, QA, and worker agents are dropped.
Its native subagents (`invoke_subagent`, custom agents, `/swarm`, `/run-workflow`) take only the tiers `inherit`, `flash_lite`, `flash`, and `pro`,
which cannot pin a model family or an effort.
So every reviewer, quality assurance (QA) agent, or worker that must run on an exact family and effort is a headless `agy -p` process,
the same shape as a Codex `codex exec` worker.
Recorded against `agy` 1.5.27; re-check the flags with `agy --help` after an upgrade.

## Command shape

`agy` has no working-directory flag, so run it from the directory the agent works in (its `cwd` is echoed in the first event):

```bash
cd <dir> && agy -p "<brief>" --model <base id> --effort <level> \
  --mode <plan | accept-edits> \
  --settings '{"permissions":{"allow":["command(<prefix>)", "..."]}}' \
  --json-schema <schema path> --output-format stream-json \
  > <evidence>/agy-events.jsonl 2> <evidence>/agy-stderr.log
jq -c 'select(.event == "result") | .result' <evidence>/agy-events.jsonl > <evidence>/agy-result.json
```

`--json-schema` is optional; use it whenever the caller has a report schema.
`--output-format json` prints only the result object, without the events, when the model check below is not needed.

## Model and effort

Always pass the base id with a separate `--effort`; never an effort-suffixed id, which conflicts with `--effort`.

| Tier | Flags |
| --- | --- |
| reviewer and QA | `--model gemini-4-neon --effort medium` |
| implement | `--model gemini-4-hydrogen --effort high` |
| hard | `--model gemini-4-neon --effort high` |
| simple | `--model gemini-4-hydrogen --effort medium` |
| manager and lead | the board's Parity (`gemini-4-neon` at `medium` and `xhigh`) |
| frontier, opt-in only | `--model gemini-4-carbon --effort high` |

Confirm the model from the run itself, not from the command line:
the first `stream-json` event is `{"event": "init", "conversation_id": ..., "init": {"model": ..., "cwd": ..., "permission_mode": ...}}`.
`init.model` must be the tier's base id and `init.cwd` the intended directory; anything else, stop the run and dispatch again.
Effort and `--mode` are not echoed: an invalid model and effort pair exits with an error before the run starts, so the flag is the record.
Write the conversation id, model, and effort wherever the caller tracks agents (the board's Agents row in `project:manager-loop`).

## Modes and the allow-list

- The default headless mode is not read-only: it writes files.
  Shell commands are denied unless allow-listed, and stderr names the missing `command(...)` rule.
- A reviewer or QA agent runs with `--mode plan`, which is mandatory for every read-only run.
  Plan mode edits nothing in the repository; it writes its own `implementation_plan.md` only under `~/.gemini/antigravity-cli/brain/<conversation id>/`.
- An editor or worker runs with `--mode accept-edits`, which lets it write files.
- `--settings` takes a JSON object of `settings.json` keys for this run only (never saved).
  Its `permissions.allow` list names the shell commands the run may execute, each as `command(<prefix>)`.
  The match is by prefix: `command(git diff)` allows `git diff --stat main...HEAD`.
- Files inside the run's directory need no rule, but a file outside it (a skill's `references/` in the plugin install) is denied until the list has `read_file(<directory>)`, which also matches by prefix.
  Put the skill directory there whenever the brief tells the agent to read the skill's references.
- List exactly what the brief needs.
  A reviewer gets read commands only, such as `command(git diff)`, `command(git log)`, `command(git show)`, `command(gh pr view)`, and `command(gh pr diff)`; never a bare `command(git)` or `command(gh)`, which would also allow `git push` and `gh pr merge`.
  A QA agent adds its check scripts, such as `command(uv run <script path>)`.
  A worker adds its card's gate commands and the `git` and `gh` subcommands it needs (`command(git add)`, `command(git commit)`, `command(git push)`, `command(gh pr create)`).
- Network commands work when allow-listed: an allow-listed `git ls-remote https://...` reached a public remote from a worker run, so `git push` and `gh` need no separate network setting (unlike Codex `network_access`).
- A worker in a linked git worktree commits with the same flags; no extra writable-root setting is needed (unlike Codex).
- Use `--dangerously-skip-permissions` only when a worker's gate needs more than an allow-list can name; then the preamble's rules are the only barrier, as with Codex `danger-full-access`.

## Structured report

`--json-schema <path or inline JSON>` enforces the final message, the way Codex `--output-schema` does.
The result object (the whole `--output-format json` output, or the `result` field of the final `stream-json` event) carries:
`conversation_id`, `status` (`SUCCESS` on success), `response`, `structured_output`, `num_turns`, `duration_seconds`, and `usage`.
Read the report from `structured_output`, the schema-shaped object; `response` holds the same JSON as a string.

A denied tool does not fail the run.
When the agent cannot continue without a denied permission, the run still exits 0 with `status: "SUCCESS"`, an empty `response`, and a stderr line that starts `no output produced` and names the missing rule.
So treat an empty `response`, or any `auto-denied` line in `agy-stderr.log`, as a failed dispatch: add the missing rule if the brief needs it, and dispatch again.

## Follow-up rounds

`agy -p "<continuation>" --conversation <conversation id>` resumes the same conversation headless, with its earlier turns in context.
Pass the full flag set again (model, effort, mode, settings, schema), because `--settings` is never saved.
A new run with the continuation line and the decided findings works too, when the old conversation is gone or polluted.

## Questions

A headless run cannot prompt anyone.
The brief tells the agent to put open questions in its report (the worker schema's `questions` field), and the caller records them where its owner sees them (the board in `project:manager-loop`).
Only an interactive `agy` session has the `ask_question` tool.

## Inside an Antigravity session

In an interactive `agy` session the driver is the lead tier (`gemini-4-neon` at `xhigh`).
Its native `invoke_subagent` cannot pin a family, so exact-tier delegation runs a headless `agy -p` from the session's shell with the flags above.
`/swarm` and `/run-workflow` take only the `inherit`, `flash_lite`, `flash`, and `pro` tiers, so they are not used for tier-exact work.
When no headless run is possible, the skill's inline fallback applies in the session itself.

## Review panels

One reviewer per dispatch by default.
A panel runs only when the caller asks for one: at most three read-only processes in parallel, one per brief (for `project:pr-review-toolkit`, the risk groups of `review-panel-protocol.md`), each accounted for in the synthesis.

## macOS git caveat

On macOS, `/usr/bin/git` is the Xcode shim, and it fails inside the `agy` sandbox (`xcode-select: unable to read data link`).
Allow-listed `git` commands ran normally, so keep every `git` call the brief needs in the allow-list.
For `git` that the sandbox itself runs, put Homebrew git ahead of `/usr/bin` on `PATH`.
