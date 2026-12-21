---
name: model-router
description: "Use this skill when deciding which model and effort tier to assign to a role or task, checking cross-platform model parity across Claude Code, OpenAI Codex, Antigravity (agy), and GitHub Copilot CLI, routing work across available seats or slots, or looking up how to dispatch a subagent or cross-platform worker. Other skills and plugins defer to this skill for the canonical parity table and platform dispatch recipes."
metadata:
  summary: "Holds the canonical model-tier parity table across Claude Code, OpenAI Codex, Antigravity, and Copilot CLI, plus seat-based routing rules and same-host versus cross-platform dispatch recipes used by all other skills and plugins."
---

# Model Router

Single source of truth for model-tier parity, seat-based platform selection, and
same-host versus cross-platform dispatch across the marketplace.
Other skills (`project:agent-fanout`, `project:manager-loop`, `project:epic-dev`,
`project:implementation-planning`, `project:pr-review-toolkit`, and review or QA
skills in other plugins) name **tiers** and defer here for the exact model ids,
effort levels, and dispatch mechanics.

## Canonical tier and parity table

| Tier | Claude Code | OpenAI Codex | Antigravity (`agy`) | Copilot CLI and other systems | Use for |
| --- | --- | --- | --- | --- | --- |
| frontier (opt-in only) | Fable `high` or `xhigh` | Astra (`gpt-6.3-astra`) `high` or `xhigh` | Carbon (`gemini-4-carbon`) `high` | a frontier model only if the user names one | long-horizon advice the user asks for or names |
| lead | Opus `xhigh` | Sol (`gpt-6.2-sol`) `xhigh` | Neon (`gemini-4-neon`) `xhigh` | strongest available model | session driver, requirements, architecture, phase planning, supervision, synthesis |
| manager | Opus `medium` | Sol (`gpt-6.2-sol`) `medium` | Neon (`gemini-4-neon`) `medium` | strong reasoning model | the mechanical loop manager of `project:manager-loop`: dispatch, verify, review, merge |
| hard | Opus `high` | Sol (`gpt-6.2-sol`) `high` | Neon (`gemini-4-neon`) `high` | strong reasoning model | hard implementation: high-risk invariants, repeated non-mechanical failures |
| implement | Opus `medium` | Terra (`gpt-6.1-terra`) `high` | Helium (`gemini-helium`) `high` | balanced coding model | straightforward implementation from an approved plan, including computer use |
| reviewer | Opus `medium` | Sol (`gpt-6.2-sol`) `medium` | Neon (`gemini-4-neon`) `medium` | strong reasoning model | PR review lenses, QA, and validation agents |
| simple | Haiku `max` | Luna (`gpt-6-luna`) `max` | Helium (`gemini-helium`) `medium` | fastest model that passes the gates | brute-force, simple, fully specified changes |

### Non-negotiable routing rules

1. **Lead default:** Every lead role defaults to the lead tier (Opus `xhigh`,
   Sol `xhigh`, or Neon `xhigh`), including project initiation, architecture,
   phase planning, supervision, and final synthesis.
2. **Mechanical manager:** The loop manager of `project:manager-loop` is
   mechanical and runs one tier below the lead, on the manager tier (Opus, Sol,
   or Neon at `medium`).
3. **Frontier is strictly opt-in:** Never promote a role to the frontier tier
   (Fable, Astra, Carbon) on your own judgment. Use it only when the user
   explicitly asks, for long-horizon jobs or planning the user names, or when an
   approved plan lists an explicit frontier trigger.
4. **Retired families:**
   - **Claude Sonnet** is retired from Claude routing: on FrontierCode 1.1, Opus
     at `medium` scores higher than Sonnet at `xhigh` for about half the cost
     per task.
   - **Antigravity Hydrogen** is retired and replaced by
     **Helium (`gemini-helium`)** (`high` for `implement`, `medium` for
     `simple`).
5. **Antigravity id syntax:**
   - Headless CLI (`agy -p`) always takes the base model id plus a separate
     `--effort` (`--model gemini-helium --effort high`, `--model gemini-4-neon --effort medium`),
     never an effort-suffixed id.
   - Interactive native subagents (`invoke_subagent` on `agy` 1.6.1+) take the
     exact display name in `Model`, such as `Gemini Neon (XHigh)`,
     `Gemini Neon (High)`, `Gemini Neon (Medium)`, `Gemini Helium (High)`,
     `Gemini Helium (Medium)`, or `Gemini Carbon (High)`.
6. **Three controls for delegation:** Worker tiers (`simple`, `implement`,
   `hard`) perform near lead quality only when three controls are present: a
   full lifecycle brief with exact values and named tests, mechanical gates
   (lint, typecheck, tests, zero new diagnostics), and lead verification of the
   result. If any control is missing, keep the work on `hard` or `lead`.
7. **Escalation ladder:** Escalate a worker one tier (`simple` -> `implement` ->
   `hard` -> `lead`) on the first non-mechanical failure, an unresolved
   architecture choice, or a task that touches data integrity, encryption,
   concurrency, authorization, or another high-risk invariant.

## Routing by available seats and capabilities

When a caller needs to place a task of tier `T`, select the platform in this
order:

1. **Capabilities first:** Match required capabilities (`computer-use`, `gui`,
   `browser`, `gpu`, `macos`, `network`). Computer use and visible graphical
   user interface (GUI) runs act on the owner's machine: they stay on the
   active host with the owner's announced consent every time and are never
   delegated cross-platform.
2. **Cross-family review when seats allow:** For `reviewer` and QA roles, prefer
   a different model family from the implementer when a second seat is open
   (for example, Claude implementer reviewed by Codex or Antigravity, or vice
   versa).
3. **Same-host native dispatch next:** When the active host has an open seat for
   tier `T`, use its native subagent surface first (lowest overhead, reactive
   wakeups, in-context follow-ups):
   - **Claude Code:** `Agent` tool with `model` + effort and `run_in_background: true`.
   - **OpenAI Codex:** native subagents or configured TOML custom agents.
   - **Antigravity (`agy` 1.6.1+):** native `invoke_subagent` with the tier's
     exact `Model` display name (see `references/antigravity-dispatch.md`),
     unless the task requires enforced `--mode plan` read-only sandboxing or
     `--json-schema`, which stay on headless `agy -p`.
   - **Copilot CLI:** configured `.agent.md` custom agents.
4. **Cross-platform dispatch when overflowing or scheduled:** When the active
   host's seat is full, quota-limited, or the owner opened slots on another
   platform (as in `project:manager-loop`), dispatch a headless worker on that
   platform (`codex exec`, `agy -p`, `copilot -p`).
5. **Graceful fallback:** Use an exact alias only when the current runtime
   exposes it; otherwise apply the capability class in the Copilot column. If no
   subagent or headless surface is available, run the same role prompt
   sequentially in fresh contexts or follow the calling skill's inline fallback.

## Role-to-tier quick map

| Role | Default tier | Notes |
| --- | --- | --- |
| Lead / session driver / architect / phase planner | `lead` | Owns requirements, architecture, irreversible decisions, supervision, synthesis. |
| Loop manager (`project:manager-loop`) | `manager` | Mechanical tick: dispatch, verify, review, merge; never designs or edits product code. |
| Frontier consult | `frontier` (opt-in) | Only when the user asks, or for long-horizon jobs/planning the user names. |
| Explorer / scout | `simple` or `implement` | Bounded facts; the lead re-verifies the keystone fact. |
| Implementer | `implement` (`simple` for brute-force, `hard` for high-risk invariants) | One per issue/card and worktree; full lifecycle contract. |
| Reviewer / QA / validator / seam reviewer | `reviewer` | Fresh context; use `hard` or `lead` for high-risk invariants. |

## Dispatch references

- `references/antigravity-dispatch.md` — Antigravity (`agy` 1.6.1+) native
  `invoke_subagent` exact-model dispatch, transcript model verification,
  `schedule` self-pacing, headless `agy -p` flags/modes/allow-lists/hook checks,
  native agent installation, and macOS `git` caveat.
- `references/platform-dispatch.md` — Claude Code, OpenAI Codex (native and
  `codex exec`), GitHub Copilot CLI, cloud workers, remote hosts, and
  no-subagent fallback recipes.
