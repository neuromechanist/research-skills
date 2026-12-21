---
name: workflow-reference
description: This skill should be used when executing the epic-dev workflow, creating epic branches, managing sprint phases, working with git worktrees for phased feature development, or when the user mentions "epic dev", "epic-dev", "/epic-dev", "epic workflow", "sprint phases", "phased development", or "git worktree workflow".
version: 0.1.2
metadata:
  summary: "Provides the procedural reference for epic development: phase sizing, the epic-versus-single-change decision, git worktree and branch commands, GitHub issues with sub-issues, state files, and phased pull request delivery. The epic-dev skill and command follow it."
---

# Epic/Sprint Development Workflow Reference

Procedural reference for multi-phase feature development using git worktrees, GitHub issues with sub-issues, and phased PR delivery.

## Phase Sizing and Epic-vs-Single Decision

One phase = one independently reviewable and testable PR: roughly one
subsystem, one migration, or up to ~500 net lines of non-generated change.

- The description contains 2+ such units -> epic (this workflow).
- Exactly one unit -> single-phase shortcut (below), or simply the
  engineering-loop skill without epic machinery.
- Unsure how to break a description into phases: each phase must have its own
  testable Definition of Done; if two candidate phases can only be tested
  together, they are one phase.

Slug derivation for names: take the phase title, drop stopwords, keep 2-3
words with the object noun first, kebab-case ("backend-metrics",
"sync-engine"; never "implement-the-new-backend-metrics").

Related skills, invoked by their fully qualified `project:<skill>` names through the host's skill-invocation mechanism: implementation-planning (writing each phase plan),
agent-fanout (parallel implementers, one worktree each), engineering-loop
(the inner loop within a phase), debugging (when a phase's tests fail for
unclear reasons).

## Model handoff by phase

Follow `project:model-router` and `agent-fanout` driver mode. The session driver is the lead tier
(Claude Opus, Codex Sol, or Antigravity Neon at `xhigh`) and keeps epic decomposition,
architecture, phase plans, and contested findings (Fable, Astra, or Carbon only when
the user asks or for long-horizon planning the user names). Named workers
implement the approved brief in the isolated worktree: Opus `medium`, Terra
`high`, or Helium `high` by default, Opus, Sol, or Neon `high` for hard phases, Haiku `max`,
Luna `max`, or Helium `medium` for brute-force simple edits. Fresh Opus, Sol, or Neon `medium`
reviewers review each phase per the review-convergence rules (two rounds at most). Close/remove
one-off agents after their reports are incorporated.

## Branch Strategy Decision Tree

Determine the integration branch and branching model:

1. **Integration branch detection:**
   - If `develop` branch exists (local or remote): integration branch = `develop`
   - Otherwise: integration branch = default branch (`main` or `master`)

2. **Epic branch:**
   - Named: `feature/issue-{N}-epic-{short-name}`
   - Created from: integration branch
   - Purpose: collects all phase PRs before final merge to integration

3. **Phase branches:**
   - Named: `feature/issue-{N}-phase{X}-{short-name}`
   - Created from: epic branch
   - Merged to: epic branch (squash merge)

4. **Single-phase shortcut:**
   - If only one phase, skip the epic branch layer
   - Create feature branch directly from integration branch
   - Merge directly to integration branch, after the one ask (that PR is the final merge)

## State File Format

Persistent state stored in `.claude/epic.local.md` (gitignored via `.claude/*.local.md`):

```yaml
---
epic_issue: 132
epic_title: "Feature: Community Dashboard"
integration_branch: develop
epic_branch: feature/issue-132-epic-dashboard
worktree_base: "../epic-dashboard"
phases:
  - number: 1
    title: "Backend metrics collection"
    issue: 133
    branch: "feature/issue-133-phase1-metrics"
    status: complete       # pending | in_progress | complete
    pr: 135
  - number: 2
    title: "Dashboard frontend"
    issue: 134
    branch: "feature/issue-134-phase2-frontend"
    status: pending
    pr: null
current_phase: 2
approval_mode: epic        # epic (default) | per-phase; missing means epic
created_at: "2026-02-02T12:00:00Z"
---

## Notes
Running notes about the epic, decisions made, blockers encountered.
```

Status transitions: `pending` -> `in_progress` -> `complete`

Approval modes: `approval_mode` takes two values: `epic` (the default; phase plans and phase merges proceed after review) and `per-phase` (the owner approves each phase plan and each phase merge into the epic branch). Any other rule the owner sets is written in the state notes and followed.

## Git Worktree Operations

All worktree paths use absolute paths (Bash calls do not persist `cd`).

**Create epic worktree:**
```bash
REPO_ROOT=$(git rev-parse --show-toplevel)
PARENT=$(dirname "$REPO_ROOT")
git worktree add "$PARENT/epic-{short-name}" -b feature/issue-{N}-epic-{short-name} {integration_branch}
```

**Create phase worktree from epic branch:**
```bash
git worktree add "$PARENT/{short-name}-phase{X}" -b feature/issue-{N}-phase{X}-{short-name} feature/issue-{EPIC}-epic-{epic-name}
```

**Clean up worktree after merge:**
```bash
git worktree remove "$PARENT/{worktree-name}"
git branch -d feature/issue-{N}-phase{X}-{short-name}
```

**Handle existing worktree:** Before creating, check:
```bash
git worktree list | grep -q "{branch-name}" && echo "EXISTS" || echo "NEW"
```

## GitHub Operations

Semantic line breaks remain the default for prose source. Text posted to
GitHub (issue and pull-request bodies, comments, reviews, and discussions) is
the exception: keep each paragraph and list item on one source line, separate
paragraphs with blank lines, and do not insert sentence- or clause-level
newlines inside a paragraph.

**Create epic issue:**
```bash
gh issue create --title "Epic: {description}" --label "feature" --body "{body with phase breakdown}"
```

**Create phase sub-issue and link:**
```bash
PHASE_ISSUE=$(gh issue create --title "Phase {X}: {title}" --label "feature" --body "Part of #{epic_issue}" | grep -o '[0-9]*$')
gh sub-issue add {epic_issue} --sub-issue-number $PHASE_ISSUE
```

**Create PR to epic branch:**
```bash
gh pr create --base {epic_branch} --title "Phase {X}: {title}" --body "Closes #{phase_issue}\n\nPart of epic #{epic_issue}"
```

**Squash merge (phase PRs into the epic branch only):**
```bash
gh pr merge --squash --delete-branch
```

Merge-strategy rule: phase PRs squash-merge into the epic branch to keep it
readable; the FINAL epic-to-integration merge uses a regular merge
(`gh pr merge --merge`) to preserve history, unless the user directs
otherwise. When a local convention conflicts with the user's standing merge
preference, surface the conflict once, before the first merge runs, not
after several.

**Create final PR (epic to integration):**
```bash
gh pr create --base {integration_branch} --title "{epic_title}" --body "Closes #{epic_issue}\n\n## Phases completed\n{list}"
```

## Confirmation Points

**Confirm (pause and ask):**
- Epic plan: before creating issues and branches, present the full plan, ending with the default line ("Default: phases auto-merge into the epic branch after review; I ask once, before merging the epic into {integration_branch}. Tell me if you want per-phase plan approval or a different merge rule."); approving it also approves each phase plan and each reviewed phase merge
- Phase merge: only when `approval_mode` is `per-phase`, before each phase PR merges into the epic branch
- Implementation plan: only when the state's `approval_mode` is `per-phase`; then the lead writes the phase plan, presents it, and waits for approval (in plan mode where the host has one); by default the lead writes the phase plan to the state notes or a plan file and proceeds
- Unfixable Critical finding: an accepted Critical finding that cannot be fixed within the phase
- Unnamed Heavyweight work: a phase that needs Heavyweight-register work the approved epic plan did not name
- Final epic merge: before merging epic branch to integration

**Auto-proceed (no confirmation):**
- Repository detection
- Branch and worktree creation (after plan confirmed)
- Issue and sub-issue creation (after plan confirmed)
- State file updates
- Running tests
- Phase implementation plans (default `approval_mode: epic`)
- Review fixes, the delta review, and phase merges under the default `approval_mode: epic` (per `pr-review-toolkit` `review-convergence.md` reference)
- Recovery from CI failures, conflicts, and silent agents (per `engineering-loop` `unblock-rules.md` reference)
- Worktree cleanup after merge
- PR creation

## Variation Handling

### No develop branch
Auto-detected. Use `main` (or `master`) as integration branch. All other workflow steps are identical.

### Single-phase feature
When the user describes only one phase or says "just one phase":
- Skip epic worktree creation
- Create feature branch directly from integration branch: `feature/issue-{N}-{short-name}`
- Create single issue (no sub-issues needed)
- PR targets integration branch directly
- That PR is the final merge: after its review converges, it gets the one ask before merging; no seam review, since there is no epic branch
- The presented plan's default line becomes: "Default: I ask once, before merging this PR into {integration_branch}. Tell me if you want plan approval or a different merge rule."

### Resume interrupted epic
When invoked with `--resume`:
- Read `.claude/epic.local.md`
- Find the first phase with status != `complete`
- Check if its worktree exists; if so, switch to it
- If worktree does not exist, create it
- Continue from where the phase left off

### Next phase
When invoked with `--next-phase`:
- Read state, find next `pending` phase
- Mark it `in_progress`, create worktree, begin execution

### Finalize
When invoked with `--finalize`:
- Skip to Phase 3 (final PR from epic branch to integration)

## Integration with Other Skills/Commands

- **Plan mode**: by default the lead writes each phase plan to the state notes or a plan file and proceeds without a plan-mode stop; only when `approval_mode` is `per-phase`, use plan mode where the host has one (Claude Code's plan mode; on Codex, Copilot, and Antigravity, present the written plan and wait for approval)
- **`project:pr-review-toolkit`**: Invoke before merging each phase PR and the final epic PR; its `review-convergence.md` reference caps review at two rounds. The final epic PR, and any promotion of an integration branch into a release branch (for example `develop` to `main`), uses lens `seam` (mode `epic` or `promotion`) per its `seam-review.md` reference
- **`project:engineering-loop`**: Optionally follow within a phase for the single-PR change workflow (user decides)
- **TodoWrite**: Track all phases and steps throughout

## Naming Conventions

Keep names short and lowercase with hyphens:
- Epic: `epic-{2-3 word slug}` (e.g., `epic-dashboard-metrics`)
- Phase: `phase{N}-{2-3 word slug}` (e.g., `phase1-backend-metrics`)
- Worktree dirs: same as branch slug without `feature/issue-N-` prefix
