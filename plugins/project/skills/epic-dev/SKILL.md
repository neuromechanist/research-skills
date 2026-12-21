---
name: epic-dev
description: Execute the phased epic development workflow, the skill form of the /epic-dev command for hosts without plugin commands (such as Codex). Use when the user asks for "epic dev", "epic-dev", "/epic-dev", "run the epic workflow", "create an epic", "resume the epic", "--resume", "--next-phase", "--finalize", phased feature delivery, sprint phases, GitHub sub-issues, or git worktrees for multi-phase implementation.
user-invocable: false
metadata:
  summary: "Executes the phased epic workflow end to end: repository detection, an epic issue with sub-issues, one worktree and one reviewed pull request per phase, and a seam review before the epic merges. It is the skill form of the /epic-dev command for hosts without plugin commands, such as Codex."
---

# Epic Development Workflow

Skill form of the `/epic-dev` workflow for hosts without plugin commands, such as
Codex. Use `workflow-reference` for command snippets, state shape, and
variation details, then follow this procedure as the execution contract.

## Operating Rules

- Execute repository detection, GitHub lookups, worktree setup, tests, commits, PR creation, and cleanup directly when prerequisites are valid.
- Approval model (default): approving the epic plan also approves each phase's implementation plan, which the lead writes and the implementer follows without a separate approval stop, and the squash merge of each phase PR into the epic branch once its `pr-review-toolkit` review converges per `review-convergence.md` with every finding fixed, rejected with a reason, or filed.
- The one default ask comes at the end: all phases merged into the epic branch, the seam review run and its findings resolved, and the epic ready to merge into the integration branch (for a single-phase feature, before its one PR merges). Never merge the epic into the integration branch without that approval.
- Other stops are exceptional: an accepted Critical finding that cannot be fixed within the phase, a phase that needs Heavyweight-register work the approved epic plan did not name (privacy, auth, what data leaves the device, public contracts), and the cases under Error Handling.
- The owner can change the default, recorded in the state file. `approval_mode` takes two values: `epic` (the default; phase plans and phase merges proceed after review) and `per-phase` (the owner approves each phase plan and each phase merge into the epic branch). Any other rule the owner sets is written in the state notes and followed.
- When anything blocks progress, follow the `project:engineering-loop` skill's `unblock-rules.md` reference: every wait has a limit and a next action.
- Use absolute paths in shell commands. Do not rely on a previous `cd`.
- Track progress with the active planning tool when available.
- Do not use `codex/` branch prefixes. Prefer `feature/issue-{N}-...`, `patch/...`, or `chore/...` per project rules.
- Do not use emojis in issues, PRs, commits, or generated state.
- Route models per `project:model-router` (and `project:agent-fanout` for fan-out rules). A Sol (`xhigh`) driver orchestrates and owns
  epic design, phase plans, and unresolved architecture; Terra (`high`)
  implements, Sol (`high`) takes hard phases, Sol (`medium`) reviews, and Luna
  (`max`) handles only brute-force simple edits.
  On Antigravity, Neon (`gemini-4-neon`) drives at `xhigh`, takes hard phases at
  `high`, and reviews at `medium`; Helium (`gemini-helium`) implements at
  `high` and handles brute-force edits at `medium`.
- Semantic line breaks remain the default for prose source, except text posted
  to GitHub (issue and pull-request bodies, comments, reviews, and
  discussions). There, keep each paragraph and list item on one source line,
  separate paragraphs with blank lines, and do not insert sentence- or
  clause-level newlines inside a paragraph.

## Phase 0: Repository Detection

1. Invoke the `project-preflight` skill's bundled
   `<project-plugin-root>/scripts/project-preflight --format json` executable by absolute path from the target repository
   (`<project-plugin-root>` is the parent of the `skills/` directory that contains this skill, as the `project-preflight` skill defines it);
   plugin helpers are not on `PATH`.
   This is a read-only startup probe for the repository, shell, terminal, GitHub CLI, and native-agent surface.
   It never spawns agents or prints credentials.
2. Validate required values before continuing:
   - `INTEGRATION_BRANCH`
   - `REPO_ROOT`
   - `CURRENT_BRANCH`
3. If preflight reports `ERROR` or a required field is empty, report the exact
   diagnostic and stop. Optional capability states (`gh_*`, `native_agent_*`)
   are diagnostics, not repository-detection failures.
4. Before a GitHub operation, require `has_gh=true`. If it is false, use the
   separate `gh_command_status`, `gh_network_status`, `gh_auth_status`, and
   `gh_token_status` fields to tell the user whether to install `gh`, repair
   network access, or run `gh auth login`; never collapse a network failure into
   a generic unauthenticated message. If `gh_child_credential_status=mismatch`,
   explain that the current shell and its child do not see the same credentials.
5. If the project requires sub-issue operations and `gh-sub-issue` is absent,
   install it with `gh extension install agbiotech/gh-sub-issue` after normal
   approval rules for networked commands.
6. Read existing state from `.claude/epic.local.md` if present. Runs on any host
   keep using that file, so the skill and the `/epic-dev` command share one state.

## Mode Parsing

Interpret the user request:

| Input | Mode | Action |
| --- | --- | --- |
| `--resume` | Resume | Read state, find the current incomplete phase, and continue. |
| `--next-phase` | Next phase | Read state, find the next pending phase, and start it. |
| `--finalize` | Finalize | Skip to the final epic PR and cleanup. |
| Any other text | New epic | Treat the text as the epic description. |
| Empty request | New epic | Ask for the epic description. |

For resume modes, validate state fields before acting: `epic_issue`,
`epic_branch`, `integration_branch`, `phases`, and `current_phase`; read
`approval_mode` too, where a missing value means `epic`.

## Phase 1: Epic Setup

1. Gather the epic description and phase breakdown. Suggest phases when the user has not provided them, using the sizing rule in `workflow-reference` (one phase = one independently reviewable and testable PR, roughly one subsystem or up to ~500 net changed lines; if two candidate phases can only be tested together, they are one phase). If the description contains only one such unit, use the single-phase shortcut.
2. Present the plan for confirmation:

   ```text
   Epic: {title}
   Integration branch: {INTEGRATION_BRANCH}
   Epic branch: feature/issue-{N}-epic-{slug}

   Phases:
   1. {phase 1 title}
   2. {phase 2 title}

   Proceed?
   Default: phases auto-merge into the epic branch after review; I ask once, before merging the epic into {INTEGRATION_BRANCH}. Tell me if you want per-phase plan approval or a different merge rule.
   ```

3. After confirmation, create the epic issue, phase sub-issues, and links:
   - `gh issue create --title "Epic: {title}" --label "feature"`
   - `gh issue create --title "Phase {X}: {title}" --label "feature"`
   - `gh sub-issue add {epic_issue} --sub-issue-number {phase_issue}`
4. Create the epic worktree from the integration branch unless this is a single-phase feature.
5. Write `.claude/epic.local.md` using the format in `workflow-reference`, with `approval_mode: epic` unless the owner asked for `per-phase` or another merge rule (record that rule in the state notes).
6. Ensure `.claude/*.local.md` is ignored without overwriting existing `.gitignore` customizations.

For a single-phase feature, skip the epic worktree and sub-issues. Create one
feature branch from the integration branch and target the integration branch
directly.
That PR is the final merge, so after its review converges it gets the one ask
before merging; no seam review is needed, since there is no epic branch.
The presented plan's default line becomes:
"Default: I ask once, before merging this PR into {INTEGRATION_BRANCH}. Tell me if you want plan approval or a different merge rule."

## Phase 2: Sprint Execution

For each phase, starting from the current state:

1. Create or reuse the phase worktree from the epic branch.
2. Mark the phase `in_progress`.
3. Have the lead define the phase architecture, open judgment calls, exact
   files, decisions, tests, and gates, and write the worker-executable plan
   to the state file's notes or a plan file.
   Proceed without an approval stop; the epic plan approval covers it.
   Only when `approval_mode` is `per-phase`, present the phase plan and wait
   for approval before delegating.
4. Delegate implementation in the isolated phase worktree to a named Terra
   (`high`; Sol `high` for hard phases) worker using the full lifecycle brief from `agent-fanout`. The lead does not
   hand over unresolved design choices.
5. Add focused tests for changed behavior and run the relevant verification.
6. Commit atomic changes with concise messages.
7. Push and create a PR targeting the epic branch:

   ```bash
   git -C "{phase_worktree}" push -u origin {phase_branch}
   gh pr create --base {epic_branch} --title "Phase {X}: {title}" --body "{body}"
   ```

8. Review the phase PR with `pr-review-toolkit` and follow its
   `review-convergence.md` reference: one full round, fixes committed on the
   phase branch (a large fix: one fix PR based on the phase branch), a delta
   round only if round 1 was substantial, no third
   round. Send security, concurrency, authorization, data-integrity, or
   architectural findings to Sol before fixing them.
9. Squash merge the phase PR when the convergence merge gate passes.
   With `approval_mode: epic`, do not ask the user; with `per-phase`, present
   the review outcome and wait for the owner's approval of this merge; with a
   rule in the state notes, follow it.
   A single-phase PR targets the integration branch and always gets the one
   ask (see the single-phase shortcut).
10. Update state, remove the phase worktree, close/remove completed one-off
    agent threads, and continue to the next phase.

## Phase 3: Epic Finalization

1. Create the final PR from the epic branch to the integration branch.
2. Run project tests or the best available integration verification from the epic worktree.
3. Review the final PR with `pr-review-toolkit`, lens `seam`, mode `epic` (its `seam-review.md` reference): one integration-scoped reviewer checks the epic's goals against evidence, cross-phase seams, changelog, version, and doc accuracy, and unresolved phase-review follow-ups, not content the phase reviews covered; same two-round limit. Run the same lens in mode `promotion` before an integration branch merges into a release branch.
4. Present the final review summary and ask for merge approval; this is the default's one ask, and the epic never merges into the integration branch without it.
5. Merge the final PR with a regular merge (`--merge`) to preserve per-phase history; only squash if the user explicitly asks.
6. Close the epic issue if GitHub did not close it automatically.
7. Remove the epic worktree.
8. Close/remove completed one-off agent threads, then archive or delete the
   local state file after confirming the workflow is complete.

## Error Handling

- Detection failure: stop with the exact `project-preflight` error for missing
  repository fields; preserve the separate GitHub and optional-agent
  diagnostics for repair guidance.
- Git conflict: merge or rebase the base branch, resolve, and rerun gates. Ask the user only when a resolution needs a product decision.
- Test or CI failure: fix and rerun (two attempts), escalate to Sol with the log, then hand off with the failing command and output.
- GitHub API failure: retry twice; then show what was already created and ask whether to retry or abort.
- Merge failure: do not update state or clean up worktrees. Leave the phase marked `in_progress`.
- Dirty worktree cleanup: do not force-remove without explicit user approval.
- Corrupt state: show the invalid fields and ask whether to repair state or start a new epic.

## References

- `workflow-reference` skill: branch strategy, state file format, worktree commands, GitHub commands, and variation handling.
- `pr-review-toolkit` skill: phase and final PR review before merge.
- `manager-loop` skill: hands-off execution of an approved epic by a manager agent, with a board, parity across platforms, and structured owner questions.
