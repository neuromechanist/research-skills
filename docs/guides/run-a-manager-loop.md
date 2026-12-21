# Run a manager loop

This guide is for an owner with an approved plan of many steps and pull requests (PRs) that should run for hours or days without someone watching every turn.
A lead-tier model writes the plan pack; a manager agent then runs it tick by tick: it dispatches workers, checks their results by observation, has every PR reviewed, merges, and asks you questions through a Markdown board.
You get the plan executed, a board that shows its state at any moment, and questions only where a decision is yours.

For one change, use the `engineering-loop` skill; for a phased feature you drive in one session, see [Run an epic](run-an-epic.md).

## Before you start

- Install the `project` plugin ([Install](../install.md)).
- `python3` (standard library only) for the board helper [`manager_board.py`](../reference/project.md#script-manager-board-py), and an authenticated `gh` for PR checks and merges.
- A Portable Operating System Interface (POSIX) system (macOS, Linux, or Windows Subsystem for Linux (WSL)), which the board's write lock needs.
- An approved plan.
  If you do not have one, plan first with the [`implementation-planning`](../reference/project.md#skill-implementation-planning) skill; the manager stops when no approved plan exists.

## Steps

### 1. Have the lead write the plan pack

```text
Turn the approved plan in .context/plans/docs/plan.md into a manager-loop plan pack.
```

The lead tier writes the pack under `.context/plans/<name>/`: the plan with a goal and a literal acceptance gate per step, one self-contained card per step in `cards/`, a shared worker preamble, the slot and collision rules (or named waves), checkpoints, and risks.
It can also hold `runbook.md`, the manager's tick and event handlers; the runbook is optional when section 0 of the plan is enough.
Section 0 of the plan tells the manager how to use it: the start prompt, precedence, merge authority, and any question classes allowed to take a default.
An executability reviewer and a design reviewer then read the pack, and every finding gets a disposition before the loop starts.

### 2. Create the board and approve the defaults

```text
Create the board for this plan pack and show me the defaults.
```

The agent runs `manager_board.py init`, adds the steps, and runs `manager_board.py card` on the cards the first dispatches will use; each must pass.
The board template ships defaults for the Parity table (which model and effort each tier maps to on each platform), the Slots (how many workers each platform may run and what it can do), and the Budget limits.
Your approval of the plan accepts them, along with the default merge authority: the manager merges each reviewed step PR into the epic or integration branch, and asks you once, before the final merge into the base branch.
The approval request ends with a line stating that default, so you can choose per-step approval or another rule instead.

### 3. Start the loop

On Claude Code, the recommended host, prefix the plan's start prompt with `/loop` and give no interval:

```text
/loop You are the manager of <project> <track>.
Run one tick of the runbook at <absolute path to runbook.md>, exactly as written, using the project:manager-loop skill.
The state is the board beside it: <absolute path to board.md>.
Your manager id is <host>-<model>, the same on every tick (for example mba-claude-opus).
...
```

The full start prompt template is in the skill's `references/plan-pack.md`.
The manager paces itself: about 30 minutes between ticks while workers run and 60 while it waits on people, and a finished worker wakes it sooner.

### 4. What happens each tick

Each tick is complete on its own, because the board carries all state:

1. The manager takes the board's lease, so only one manager runs at a time.
2. It collects events: worker reports, open PRs and their checks, your answers, dates due.
3. It verifies each report by observation: the PR's head and base, a diff inside the card's scope, and the card's acceptance gate run on the final head.
4. It has every PR reviewed by [`pr-review-toolkit`](../reference/project.md#skill-pr-review-toolkit), at most two rounds, records the review on the board, and merges only when the merge gate passes and every check is green.
5. It fills free slots with ready cards, spending against the budget, and logs every event.

The manager never writes product code, never changes the plan, a card, a gate, the parity, or a budget limit, and never answers for you.
Judgment goes up a ladder: an advisor on the lead tier for a stuck step or a contested finding, the frontier tier only when you ask or the plan lists a trigger, and you for decisions only you can make.

### 5. Watch the board and answer questions

```text
Serve the board.
```

`manager_board.py serve` starts a live page on `127.0.0.1` that refreshes every 5 seconds and shows answer buttons for open questions.
Every question is written to the board first, then asked with the host's structured question tool when the session has one; you can answer in the session or on the page.
From another machine, use a Secure Shell (SSH) tunnel (`ssh -L 8765:127.0.0.1:8765 <host>`) rather than binding to all addresses.

## Check the result

- `manager_board.py status <board>` prints the needs-you list, the dispatch plan, timeboxes, questions, and budget.
- Every `done` step with a PR has a filled `Review` cell; the board refuses `done` without one.
- `board-log.md` beside the board holds the decisions and the log, append-only.
- At the end, the board's state is `done` or `paused`, and the manager notifies you once with what is waiting.

## Common problems

- **The tick is refused.** Another manager holds the lease; the refused manager schedules one wake at the lease expiry and does nothing else.
  Hand over with `tick --state paused` on the old manager; use `--take-over` only for a manager confirmed stopped.
- **The manager stopped dispatching.** A budget row reached its limit, and `spend` refuses to pass it; raise the limit or wait for the daily or wave reset.
- **A model id is refused.** The manager asks the parity question: update the parity, add the platform as a slot, or keep it; you own that table.
- **A merge was refused by the host.** The manager does not retry or work around it; it sets the step to `owner` and asks you.
- **The manager's context grew long.** It finishes the tick and restarts with the same start prompt and manager id; the first tick of the new session reconciles the board with the PRs and worktrees.

## Platform differences

- **Claude Code** ticks with `/loop`, asks with its question tool (up to four questions per call), and runs workers in the background so a finished worker wakes the manager.
- **Codex** ticks an open interactive session from a scheduler, or runs `codex exec` once per tick headless; a headless manager asks only through the board and a notification.
- **Antigravity** (`agy` 1.6.1+) paces an interactive session with `schedule` (`TimerCondition="any"` wakes early on returning subagents) and dispatches same-host workers natively via `invoke_subagent` with exact `Model` display names, or runs `agy -p` per tick with `--mode accept-edits` and an allow-list; the first denied headless command ends the run.
- **GitHub Copilot command-line interface (CLI)** ticks interactively or from a scheduler; the skill marks these flags as not yet verified on a live install, so check them with `copilot --help`.

The per-host details are in the skill's `references/platforms.md` and in [Manager loops across hosts](../cross-agent-compatibility.md#manager-loops-across-hosts).

## See also

- [Project plugin page: manager loops](../plugins/project.md#manager-loops).
- [Fundamentals: the manager loop](../fundamentals.md#the-manager-loop) and [model tiers](../fundamentals.md#model-tiers-and-effort-levels).
- Reference: [`manager-loop` skill](../reference/project.md#skill-manager-loop), [`model-router` skill](../reference/project.md#skill-model-router), and [`agent-fanout` skill](../reference/project.md#skill-agent-fanout).
