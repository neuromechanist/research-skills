# Platform Dispatch Recipes

Concrete spawn, follow-up, and verification mechanics for Claude Code, OpenAI
Codex, GitHub Copilot CLI, cloud workers, remote hosts, and tools without
native subagents. For Antigravity (`agy`), see `antigravity-dispatch.md` beside
this file.

## Claude Code

**Spawn** with the `Agent` tool:

- `prompt`: the full brief (never a bare task line).
- `subagent_type`: `Explore` for read-only search, `Plan` for architecture
  plans, `general-purpose` for implementation, or a plugin agent such as
  `project:pr-review-toolkit` for reviews.
- `model` and effort: map the tier through `project:model-router` — Opus `xhigh`
  (`lead`), Opus `high` (`hard`), Opus `medium` (`implement`, `manager`,
  `reviewer`), Haiku `max` (`simple`), and Fable `high`/`xhigh` (`frontier`,
  opt-in only).
- `name`: set a role-descriptive name (`engine-scout`, `impl-E1-2`,
  `phase2-reviewer`) whenever you may need to follow up.
- `run_in_background: true` for parallel waves or manager-loop workers, with an
  isolated worktree per writer.
- Spawn all independent agents of a wave in ONE message (parallel tool calls).

**Follow-up and cleanup:** Address live agents with
`SendMessage({to: "<name>", message: ...})` to keep context across revision
rounds. After harvesting a final report and landing any edits, close/remove the
agent unless it has a named recurring role and a concrete next task.

## OpenAI Codex

### Native in-session subagents

Current Codex clients support native subagents and personal or project custom
agents. Standalone TOML agent files live under `~/.codex/agents/` (personal) or
`.codex/agents/` (project), with required `name`, `description`, and
`developer_instructions` plus optional `model`, `model_reasoning_effort`,
`sandbox_mode`, MCP servers, and skills.

Map tiers explicitly when the current account exposes the aliases:

- `lead`: `gpt-6.2-sol` at `xhigh`
- `manager` / `reviewer`: `gpt-6.2-sol` at `medium`
- `hard`: `gpt-6.2-sol` at `high`
- `implement`: `gpt-6.1-terra` at `high`
- `simple`: `gpt-6-luna` at `max`
- `frontier` (opt-in only): `gpt-6.3-astra` at `high` or `xhigh`

Use built-in `explorer` for bounded read-heavy mapping and `worker` for
execution when custom role files are unnecessary. Use `/agent` (CLI) or the
app/IDE controls to inspect, steer, stop, and close threads. The `project`
plugin ships opt-in `phase-planner.toml` (Sol `xhigh`) and
`implementation-worker.toml` (Terra `high`) under `agents/templates/`.

### Cross-platform / headless worker (`codex exec`)

```bash
codex exec -m <model id> -c model_reasoning_effort=<effort> \
  -s workspace-write \
  -c 'sandbox_workspace_write.writable_roots=["<main repo>/.git/worktrees/<worktree name>"]' \
  -c sandbox_workspace_write.network_access=true \
  -C <worktree> --json -o <evidence>/codex-last-message.md \
  --output-schema <schema path> \
  "<preamble + card + live facts>" \
  > <evidence>/codex-events.jsonl 2> <evidence>/codex-stderr.log
```

A worker in a linked worktree needs the two `-c` settings: under
`-s workspace-write` alone it cannot commit (`index.lock` lives in
`<main repo>/.git/worktrees/<worktree name>`, printed by
`git -C <worktree> rev-parse --git-dir`) and has no network (`git push`, `gh`,
and installs fail).

Confirm the model and effort right after launch from the worker's own session
record: the first event (`thread.started`) gives its thread id; its rollout
under `~/.codex/sessions/<yyyy>/<mm>/<dd>/rollout-*-<thread id>.jsonl` must
name the worktree as `cwd` and show the expected model and reasoning effort.
Anything else: stop it and dispatch again. Prefer `workspace-write` with those
settings; use `-s danger-full-access` only when a gate needs more, and then the
preamble's rules are the only barrier. A fix round is a new `codex exec` in the
same worktree with the continuation line, the PR number, and the decided
findings.

## GitHub Copilot CLI

### Native custom agents

Copilot personal agents live under `~/.copilot/agents/`; project agents live
under `.github/agents/`. Plugins also expose `.agent.md` profiles through
`.github/plugin/plugin.json`. Set the optional `model` frontmatter field only
when the environment exposes a stable model identifier; otherwise use capability
classes from `project:model-router`. Use `/agent` to inspect and switch agents,
and remove completed one-off agents when their reports are incorporated.

### Non-interactive worker (`copilot -p`)

Not yet verified on a live install; verify flags and session-log location with
`copilot --help` on the installed version before relying on it:

```bash
copilot -p "<preamble + card + live facts>" --model <model id> --no-ask-user \
  > <evidence>/copilot-last-message.md 2> <evidence>/copilot-stderr.log
```

Add the permission flags the card's gates need (file writes, shell, network)
once verified, and verify the model from its session log before trusting the
report.

## Cloud workers and remote hosts

- **Cloud workers** (Claude Code on the web, Codex cloud, Copilot coding agent):
  start from a branch or issue carrying the card; they report through the PR
  only and never get computer use or secrets.
- **Remote hosts** (workstations, clusters, pods): run detached with stage
  markers, heartbeat files, and a terminal marker
  (`project:engineering-loop`'s `background-jobs.md`); one block runs on one
  host from one pinned commit. For RunPod, use `ml-training:runpod`.

## Tools without native subagents

1. **Configured agents:** copy or adapt the plugin's agent templates into the
   current tool's user or project agent directory.
2. **Sequential fresh contexts:** run each role's prompt in its own fresh
   session in dependency order (explorers -> planner -> implementers in separate
   git worktrees -> reviewers), recording each report under `.context/` for the
   next role.
