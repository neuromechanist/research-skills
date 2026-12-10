# Run an epic

This guide is for anyone shipping a feature too large for one pull request (PR): a new subsystem, a documentation overhaul, or a multi-strand literature review.
An epic splits the work into phases; each phase is built in its own git worktree, opened as its own PR, reviewed, and merged into an epic branch, and the epic merges into your main branch once at the end.
You approve the plan once and answer one question at the end; the agent does the rest.

## Before you start

- Install the `project` plugin ([Install](../install.md)).
- Work in a git repository on GitHub, with the GitHub command-line interface (CLI) `gh` installed and logged in (`gh auth login`).
- The workflow links phase issues to the epic with the `gh-sub-issue` extension; the agent installs it (`gh extension install agbiotech/gh-sub-issue`) when it is missing, after the usual approval for network commands.

How you start the workflow depends on your agent:

| Agent | Start | Resume |
| --- | --- | --- |
| Claude Code, Copilot CLI | `/epic-dev "<description>"` | `/epic-dev --resume` |
| Codex | "Start an epic for ..." in plain words (the `epic-dev` skill) | "Resume the epic" |
| Antigravity | `/project-cmd-epic-dev "<description>"` (the command converted to a skill) | "Resume the epic" |

## Steps

### 1. Describe the epic

```text
/epic-dev "Restructure the documentation: quickstart, accuracy fixes, generated reference, task guides"
```

The [`/epic-dev`](../reference/project.md#command-epic-dev) command (or the [`epic-dev`](../reference/project.md#skill-epic-dev) skill) first runs the read-only [`project-preflight`](../reference/project.md#script-project-preflight) script to find the repository root, the integration branch, the current branch, and whether `gh` works.
If a required value is missing, it stops with the exact error instead of guessing.

### 2. Approve the plan

The agent proposes phases (or uses yours) and shows the plan:

```text
Epic: {title}
Integration branch: main
Epic branch: feature/issue-{N}-epic-{slug}

Phases:
1. ...
2. ...

Proceed?
Default: phases auto-merge into the epic branch after review; I ask once, before merging the epic into main. Tell me if you want per-phase plan approval or a different merge rule.
```

A phase is one independently reviewable and testable PR, roughly one subsystem or up to about 500 changed lines.
Answering "yes" is the epic approval default: it also approves each phase's implementation plan and the merge of each reviewed phase PR into the epic branch.
Ask for `per-phase` approval instead if you want to approve every phase plan and every phase merge yourself; the choice is recorded as `approval_mode` in the state file.

After you approve, the agent creates the epic issue, one sub-issue per phase, the epic branch, and an epic worktree beside your repository, and writes its state to `.claude/epic.local.md` (ignored by git).
A one-phase feature skips the epic layer: one branch, one PR into the integration branch, and the one question before it merges.

### 3. Let the phases run

For each phase, the agent:

1. creates a phase worktree from the epic branch (a second checkout on disk, so phases never touch each other's files);
2. writes the phase plan as the lead and hands the implementation to a worker agent at the implementation tier;
3. adds tests, commits atomically, pushes, and opens a PR into the epic branch titled "Phase X: ...";
4. reviews the PR with [`pr-review-toolkit`](../reference/project.md#skill-pr-review-toolkit) and fixes the findings;
5. squash-merges the PR, removes the phase worktree, and moves to the next phase.

The review follows the two-round rule: one full review; then a second review of the fix commits only, and only when the first round was substantial (for example an accepted Critical finding, or fixes that change more than 150 lines outside tests and docs).
Every finding is fixed, rejected with a reason, or filed as an issue when it concerns code the PR did not touch; there is never a third round.

### 4. Check progress at any time

```text
/epic-status
```

[`/epic-status`](../reference/project.md#command-epic-status) reads the state file and prints the epic issue, the branches, a checklist of phases with their issues and PRs, the worktrees that belong to the epic, and links to GitHub.
Codex has no commands; the same state is in `.claude/epic.local.md`, which you can open or ask the agent to summarize.

### 5. Seam review and the final merge

When every phase has merged, the agent opens the final PR from the epic branch to the integration branch and runs `pr-review-toolkit` with the `seam` lens in `epic` mode.
One integration-scoped reviewer checks what no single phase review could: whether each epic goal is met end to end, whether the changelog, versions, and docs match what landed, and whether work fell between phases.
It proposes a verdict of `ready`, `ready-with-fixes`, or `not-ready`.

Then comes the one default question: the agent shows the review summary and asks before merging the epic into the integration branch.
It merges with a regular merge to keep the per-phase history, closes the epic issue, and removes the epic worktree.

## Check the result

- During the run, the agent reports each phase review's findings and their outcomes in the session.
- `gh pr list --base <epic branch> --state merged` shows the merged phase PRs.
- Before the final merge, the agent shows the seam review's verdict, goal table, and findings, each with its outcome.
- `git worktree list` no longer shows the epic's worktrees, and the epic issue is closed.

## Common problems

- **Preflight stops the run.** A required value is empty or `gh` is not usable; the message names the fix (install `gh`, repair the network, or run `gh auth login`).
- **The agent stopped between phases.** It stops only for an accepted Critical finding it cannot fix within the phase, work the approved plan did not name (privacy, authentication, data leaving the device, public contracts), or an error such as a failed merge; read its message, then `/epic-dev --resume`.
- **A session ended mid-epic.** State lives in `.claude/epic.local.md`; `/epic-dev --resume` continues the current phase, and `--next-phase` starts the next pending one.
- **Tests keep failing.** The agent fixes and reruns twice, escalates to the lead tier with the log, then hands off with the failing command.
- **A dirty worktree blocks cleanup.** The agent does not force-remove a worktree without your approval.

## See also

- [Project plugin page](../plugins/project.md#epics-phases-and-worktrees) for the branching and worktree diagrams.
- [Fundamentals: the review loop and the epic loop](../fundamentals.md#the-epic-loop).
- [Run a manager loop](run-a-manager-loop.md) to run an approved epic hands-off over days.
- Reference: [`workflow-reference`](../reference/project.md#skill-workflow-reference) for branch names and the state file, and the [`pr-review-toolkit` agent](../reference/project.md#agent-pr-review-toolkit).
