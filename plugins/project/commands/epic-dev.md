---
description: Epic/sprint development workflow with git worktrees, GitHub issues, and phased delivery
argument-hint: "<epic description> | --resume | --next-phase | --finalize"
allowed-tools: Bash, Read, Write, Edit, Glob, Grep, Skill, Agent, AskUserQuestion, EnterPlanMode, ExitPlanMode, TodoWrite
---

# Epic Development Workflow

Orchestrate multi-phase feature development using git worktrees, GitHub issues with sub-issues, and phased PR delivery. Load the `project:workflow-reference` skill immediately for reference context.

## Core Principles

- **Full automation**: Execute all git, gh, and worktree commands automatically
- **Approval model (default)**: approving the epic plan also approves each phase's implementation plan (the lead writes it and the implementer follows it without a separate approval stop) and the squash merge of each phase PR into the epic branch once its `project:pr-review-toolkit` review converges per `review-convergence.md` with every finding fixed, rejected with a reason, or filed
- **Confirm only at strategic points**: the epic plan, then once at the end, before merging the epic into the integration branch (all phases merged, seam review findings resolved); never merge the epic without that approval. Exceptional stops: an accepted Critical finding that cannot be fixed within the phase, a phase that needs Heavyweight-register work the approved epic plan did not name (privacy, auth, what data leaves the device, public contracts), and the Error Handling cases
- **Owner can change the default**, recorded in the state file: `approval_mode` takes two values: `epic` (the default; phase plans and phase merges proceed after review) and `per-phase` (the owner approves each phase plan and each phase merge into the epic branch). Any other rule the owner sets is written in the state notes and followed.
- **Never stall**: when blocked, follow `project:engineering-loop` `references/unblock-rules.md`; every wait has a limit and a next action
- **Use absolute paths**: Bash calls do not persist `cd`; always use full worktree paths
- **Track progress**: Use TodoWrite to track all phases and steps
- **No emojis**: Never use emojis in commits, PRs, or issues
- **Model routing** (per `project:model-router`): an Opus (`xhigh`) driver
  orchestrates and owns epic design, phase plans, and unresolved architecture;
  named Opus (`medium`) agents implement, validate, and review; Opus (`high`)
  takes hard or high-risk phases; Haiku (`max`) only brute-force simple edits;
  Fable only when the user asks or for long-horizon planning the user names.
  Codex and Antigravity drivers follow the same tiers (Sol or Neon `xhigh`
  lead; see the `project:model-router` parity table).
- **GitHub prose**: Semantic line breaks remain the prose-source default, but
  text posted to GitHub (issue and PR bodies, comments, reviews, and
  discussions) is the exception. Keep each paragraph and list item on one
  source line, separate paragraphs with blank lines, and do not insert
  sentence- or clause-level newlines within a paragraph.
- **Agent cleanup**: After incorporating a final report, close/remove the
  one-off agent unless a concrete follow-up task is already assigned.

---

## Phase 0: Repository Detection

**Goal**: Detect repo configuration and validate prerequisites.

**Actions**:
1. Run `${CLAUDE_PLUGIN_ROOT}/scripts/project-preflight --format json` and parse the output.
2. **Validate all required values are present**: `integration_branch`,
   `repo_root`, and `current_branch` must be non-empty. If any are missing or
   if `ERROR` is set, report the error to the user and stop.
3. **Validate gh only when a GitHub operation is about to run**: require
   `has_gh=true`, then use `gh_command_status`, `gh_network_status`,
   `gh_auth_status`, and `gh_token_status` to give the repair-specific error.
   Do not report a generic unauthenticated state when the network or child-shell
   credential probe failed.
4. If `gh-sub-issue` is needed and missing, install it:
   `gh extension install agbiotech/gh-sub-issue`
5. Store detected values: `integration_branch`, `repo_root`, `current_branch`,
   `native_agent_status`, and `native_agent_surface`.
6. Create initial todo list tracking all workflow phases

---

## Argument Parsing

Parse `$ARGUMENTS` to determine the mode:

| Argument | Mode | Action |
|----------|------|--------|
| `--resume` | Resume | Read `.claude/epic.local.md`, find current phase, continue |
| `--next-phase` | Next phase | Read state, find next pending phase, begin it |
| `--finalize` | Finalize | Skip to Phase 3 (final PR and cleanup) |
| Any other text | New epic | Use text as epic description |
| Empty | New epic | Ask user for epic description |

For `--resume`, `--next-phase`, and `--finalize`: read the state file at `{REPO_ROOT}/.claude/epic.local.md` and jump to the appropriate phase.

---

## Phase 1: Epic Setup

**Goal**: Create the epic issue, sub-issues, and worktree structure.

**Actions**:

1. **Gather information**:
   - If no description in `$ARGUMENTS`, ask the user what they want to build
   - Ask the user to describe the phases (or suggest a phase breakdown based on the description)

2. **Present epic plan for confirmation**:
   Display a summary:
   ```
   Epic: {title}
   Integration branch: {INTEGRATION_BRANCH}
   Epic branch: feature/issue-{N}-epic-{slug}

   Phases:
   1. {phase 1 title}
   2. {phase 2 title}
   ...

   Proceed?
   Default: phases auto-merge into the epic branch after review; I ask once, before merging the epic into {INTEGRATION_BRANCH}. Tell me if you want per-phase plan approval or a different merge rule.
   ```
   Wait for user confirmation.
   Record the answer's approval mode in the state file (`approval_mode: epic` by default, `per-phase` if the owner asks; any other merge rule goes in the state notes).

3. **Execute setup** (automatic after confirmation):
   - Create epic issue: `gh issue create --title "Epic: {title}" --label "feature"`
   - For each phase:
     - Create sub-issue: `gh issue create --title "Phase {X}: {title}" --label "feature"`
     - Link: `gh sub-issue add {epic_issue} --sub-issue-number {phase_issue}`
   - Create epic worktree:
     ```bash
     PARENT=$(dirname "$REPO_ROOT")
     git worktree add "$PARENT/epic-{slug}" -b feature/issue-{N}-epic-{slug} {INTEGRATION_BRANCH}
     ```
   - Write state file to `{REPO_ROOT}/.claude/epic.local.md` (format in `project:workflow-reference`, including `approval_mode`)
   - Ensure `.claude/*.local.md` is in `.gitignore`

4. **Single-phase shortcut**: If only one phase, skip epic worktree. Create feature branch directly from integration branch. No sub-issues needed. That PR is the final merge: after its review converges, present the review summary and ask before merging it (the one ask; no seam review, since there is no epic branch). The presented plan's default line becomes: "Default: I ask once, before merging this PR into {INTEGRATION_BRANCH}. Tell me if you want plan approval or a different merge rule."

---

## Phase 2: Sprint Execution

**Goal**: Implement each phase in its own worktree, PR, and merge cycle.

**For each phase** (starting from `current_phase` in state):

### Step 2.1: Setup phase worktree
```bash
PARENT=$(dirname "$REPO_ROOT")
EPIC_BRANCH=$(read from state)
git worktree add "$PARENT/{phase-slug}" -b feature/issue-{N}-phase{X}-{slug} {EPIC_BRANCH}
```
Update state: mark phase `in_progress`.

### Step 2.2: Implementation planning
- The Opus (`xhigh`) lead writes the phase plan to the plan file or the state file's notes
- The lead fixes architecture, open judgment calls, exact files, tests, and gates.
- The plan should focus on this specific phase's scope and be executable by an
  Opus (`medium`) implementer without re-deriving design intent.
- Default (`approval_mode: epic`): proceed to implementation; the epic plan approval covers the phase plan
- Only when `approval_mode` is `per-phase`: write the plan in plan mode (`EnterPlanMode`) and wait for the user's approval through `ExitPlanMode` before implementing

### Step 2.3: Implementation
- Delegate the phase plan to a named Opus (`medium`; `high` for hard phases) implementer working only in the
  phase worktree at `$PARENT/{phase-slug}/`
- Follow the phase plan; unresolved design returns to the Opus lead
- Write tests (unit + integration)
- Run tests and verify they pass
- Make atomic commits with concise messages

### Step 2.4: PR and review
- Create PR targeting the epic branch:
  ```bash
  cd "$PARENT/{phase-slug}" && gh pr create --base {epic_branch} --title "Phase {X}: {title}" --body "$(cat <<'PREOF'
  ## Summary
  {brief description of what this phase implements}

  Closes #{phase_issue}
  Part of epic #{epic_issue}

  ## Test plan
  {test plan}
  PREOF
  )"
  ```
- Push branch: `git -C "$PARENT/{phase-slug}" push -u origin {phase_branch}`
- Review the phase PR with the `project:pr-review-toolkit` skill (start it while CI runs) and follow its `references/review-convergence.md`:
  - Round 1: one full review; every finding fixed, rejected with a reason, or filed as an issue
  - Fixes: commits on the phase branch, one push; a large fix goes in a fix PR whose base is the phase branch
  - Round 2: one delta reviewer on the fix diff, only if round 1 was substantial; no third round
- Ask the user only if an accepted Critical finding cannot be fixed within this phase

### Step 2.5: Merge and cleanup
- Squash merge when the convergence merge gate passes: run from phase worktree `gh pr merge --squash --delete-branch`
  - `approval_mode: epic` (default): no user prompt
  - `approval_mode: per-phase`: present the review outcome and wait for the user's approval of this merge first
  - Another rule in the state notes: follow it
  - A single-phase PR targets the integration branch and always gets the one ask (see the single-phase shortcut)
- Update state: mark phase `complete`, record PR number
- Remove worktree: `git worktree remove "$PARENT/{phase-slug}"`
- Delete local branch if still present
- Close/remove completed one-off agents after their reports are incorporated

### Step 2.6: Next phase
- Increment `current_phase` in state
- If more phases remain, loop back to Step 2.1
- If all phases complete, proceed to Phase 3

---

## Phase 3: Epic Finalization

**Goal**: Merge the epic branch to the integration branch.

**Actions**:

1. Create final PR:
   ```bash
   cd "$PARENT/epic-{slug}" && gh pr create --base {INTEGRATION_BRANCH} --title "{epic_title}" --body "$(cat <<'PREOF'
   ## Summary
   {description of the full epic}

   Closes #{epic_issue}

   ## Phases completed
   {numbered list of phases with PR links}

   ## Test plan
   - All phase PRs individually reviewed and tested
   - Integration tests passing on epic branch
   PREOF
   )"
   ```

2. Push epic branch: `git -C "$PARENT/epic-{slug}" push -u origin {epic_branch}`

3. Review the epic PR with `project:pr-review-toolkit`, lens `seam`, mode `epic` (its `seam-review.md` reference): one integration-scoped reviewer checks the epic's goals against evidence, cross-phase seams, changelog, version, and doc accuracy, and unresolved phase-review follow-ups, not content the phase reviews covered; same two-round limit

4. **Confirm**: Present review summary and ask user to approve final merge; this is the default's one ask, and the epic never merges into the integration branch without it

5. Regular merge to preserve per-phase history: `gh pr merge --merge --delete-branch` (phase PRs are squashed into the epic branch; the epic-to-integration merge is NOT squashed unless the user explicitly asks)

6. Close epic issue if not auto-closed: `gh issue close {epic_issue}`

7. Clean up epic worktree: `git worktree remove "$PARENT/epic-{slug}"`

8. Archive or delete state file

---

## Phase 4: Summary

**Goal**: Report what was accomplished.

**Actions**:
1. Mark all todos complete
2. Present summary:
   - Epic issue link
   - All phase PRs (with links)
   - Final PR link
   - Files modified across all phases
   - Total issues created and closed
3. Suggest next steps if any

---

## Error Handling

- **Detection script failure**: If `project-preflight` fails or returns `ERROR`, report the exact error and stop. Do not proceed with empty configuration values.
- **Git conflicts**: Merge or rebase the base branch, resolve, and rerun gates. Ask the user only when a resolution needs a product decision.
- **Test failures**: Present test output, then fix and rerun by default (root-cause the failure; never delete or weaken the failing test to pass). After two failed attempts, escalate to Opus with the log, then hand off per `unblock-rules.md`. Ask the user only if the fix would expand the phase's scope.
- **PR check failures**: Follow the CI rows of `unblock-rules.md`: two fix attempts for failures caused by the diff, one rerun for unrelated failures, then escalate or hand off.
- **GitHub API failures**: If `gh issue create` or `gh pr create` fails, report the exact error, show which issues/PRs were already created, and ask the user whether to retry or abort. Never proceed with empty issue/PR numbers.
- **Missing gh sub-issue**: Install automatically: `gh extension install agbiotech/gh-sub-issue`
- **Merge failures**: If `gh pr merge` fails, do NOT clean up worktrees or update state; the phase stays `in_progress`. Fix the cause (CI, conflicts) per `unblock-rules.md`, retry once, then report the exact error to the user.
- **Worktree already exists**: Detect and reuse existing worktree instead of creating new one.
- **Worktree cleanup failures**: If `git worktree remove` fails (dirty tree, locked), warn the user and suggest `git worktree remove --force` only after confirming no uncommitted work.
- **State file missing on resume**: Report error, ask user to start fresh or provide details.
- **State file corruption**: After reading `.claude/epic.local.md`, validate that required fields (`epic_issue`, `epic_branch`, `integration_branch`, `phases`, `current_phase`) are present and have valid values. `approval_mode` must be `epic` or `per-phase`; a missing value means `epic`. If validation fails, show what was read and ask the user to fix or start fresh.
