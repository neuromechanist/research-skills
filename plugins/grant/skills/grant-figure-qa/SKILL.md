---
name: grant-figure-qa
description: Use this skill to review grant proposal figures for compliance, resolution, accessibility, and quality. Triggers on "check grant figures", "review proposal figures", "figure QA for grant", "NIH figure requirements", or when preparing a grant for submission.
version: 0.1.0
metadata:
  summary: "Sends a grant proposal's figures to an independent reviewer that checks them against National Institutes of Health (NIH) and National Science Foundation (NSF) requirements for resolution, dimensions, fonts, color accessibility, content, and captions. It returns a structured compliance report."
---

# Grant Figure QA

Routes a grant proposal's figures to an **independent, fresh-context QA reviewer** that checks every figure for NIH/NSF compliance (resolution, dimensions, fonts, color accessibility, content, captions) and returns a structured report. This skill is a thin dispatcher: the full checklist and report format live in `references/figure-qa-procedure.md`.

## When to use

Activate when preparing a grant for submission and the figures need a compliance and accessibility pass, or when the user asks to check proposal figures.

## Why a fresh-context reviewer

A compliance pass is more trustworthy from a reviewer that did not author the figures. Run it in a separate context and pass only the proposal directory and target agency. On tools without subagents, run the procedure inline.

## Dispatch

In every branch the reviewer follows `references/figure-qa-procedure.md`.

- **Claude Code:** `Agent(subagent_type: "grant:grant-figure-qa", ...)` passing the proposal directory and agency (NIH/NSF). Honor a `no-qa` opt-out by returning immediately.
- **Codex CLI:** plugin installation exposes this skill, not a Codex subagent. To use a fresh-context Codex reviewer, first copy `agents/templates/grant-figure-qa.toml` to `~/.codex/agents/` or `.codex/agents/`, then invoke that configured agent if the current Codex surface supports `/agent`. If no Codex subagent is configured or available, use the fallback branch.
- **Copilot CLI:** plugin installation exposes this skill and, through `.github/plugin/plugin.json`, the `.agent.md` reviewer in `agents/templates/`. Invoke that configured agent when the current Copilot surface supports custom agents. If running outside a plugin install, copy `agents/templates/grant-figure-qa.agent.md` to `.github/agents/` or `~/.copilot/agents/`. If no custom agent is available, use the fallback branch.
- **Antigravity (`agy`):** plugin installation exposes this skill but not the QA agent, so run a headless read-only reviewer from the proposal directory: `agy -p "<brief>" --model gemini-4-neon --effort medium --mode plan --settings '{"permissions":{"allow":["read_file(<skill dir>)","command(git status)","command(ls)","command(identify)"]}}' --output-format stream-json`, where `<skill dir>` is this skill's absolute directory and the brief passes the proposal directory, the agency, and `references/figure-qa-procedure.md` as the file to read first. Plan mode blocks the agent's own edit tools, but allow-listed commands run unsandboxed, so the list holds read-only commands only. The brief also says: read, list, and search files with the built-in tools (`view_file`, `list_dir`, `grep_search`, `find_by_name`), and run only the listed commands, one at a time, without pipes, chains, redirection, or output flags, because the first denied command ends the run. The brief also says to list the figures with `find_by_name` instead of `find`, and to take resolution, geometry, and print size from `identify -verbose <figure>` alone, without the procedure's `grep` pipe or its `python3 -c` alternative. An empty `response` or a non-empty `denied_actions` in the result is a failed run, even at exit 0: add the rule its stderr line names and run again. With `--output-format stream-json`, a `step_update` event with state `ERROR` whose message starts with `tool call denied by pre-tool hook` is also a failed run (hook denials never appear in `denied_actions`). When the `project` plugin is installed, its `project:model-router` skill's `antigravity-dispatch.md` reference has the parity table, native `invoke_subagent` (`Model: "Gemini Neon (Medium)"`) on `agy` 1.6.1+, the model check, the conversation id, and the write surface of read commands. Inside an interactive `agy` session that does not run a headless reviewer, use the fallback branch. Optional: for in-session delegation, the `project` plugin's `scripts/project-install-agy-agents` installs this plugin's native agents (templates in `antigravity/agents/`) into `~/.gemini/config/agents/` or `.agents/agents/`, or copy a template there by hand; pass `Model: "Gemini Neon (Medium)"` on `invoke_subagent` to pin the exact tier (their default frontmatter is `pro`), and note that their commands run in `agy`'s sandbox, which blocks the network but not file writes, so a reviewer is read-only by instruction only; enforced read-only runs keep the headless recipe above.
- **Fallback** (no subagent support, or an interactive in-thread check): first locate the procedure (`$CLAUDE_PLUGIN_ROOT/skills/grant-figure-qa/references`, else `find . -type d -path '*/skills/grant-figure-qa/references' | head -1`); if it cannot be found, stop and tell the user to install the grant plugin rather than guessing requirements. Then follow `references/figure-qa-procedure.md` directly.

## The brain (do not duplicate into dispatch or agent shells)

- `references/figure-qa-procedure.md` -- locate figures, resolution/dimensions, fonts, color accessibility, content, captions, and the report format, with the NIH/NSF requirement thresholds.
