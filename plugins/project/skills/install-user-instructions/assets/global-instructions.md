## General agent defaults

### Task strategy and model routing

- Keep requirements, architecture, planning, difficult judgment, observation, supervision, load-bearing verification, and final synthesis on the lead tier: Opus, Sol, or Antigravity Neon (`gemini-4-neon`) at `xhigh`. The session driver is the lead tier; a mechanical loop manager runs below it, on Opus, Sol, or Neon at `medium`.
- Delegate by tier, passing model and effort explicitly: brute-force simple changes to Haiku `max`, Luna `max`, or Helium (`gemini-helium`) `medium`; straightforward implementation from an approved plan to Opus `medium`, Terra `high`, or Helium `high` (computer use to Opus `medium`); hard implementation to Opus, Sol, or Neon `high`; PR review to Opus `medium` (Sol `medium` on Codex, Neon `medium` on Antigravity). On Antigravity, pass the base model id with a separate effort to headless `agy -p` (never an effort-suffixed id), or the exact display name (`Gemini Helium (High)`, `Gemini Neon (Medium)`) to native `invoke_subagent`. Never route work to Sonnet or Hydrogen: Opus at `medium` outscores Sonnet at `xhigh` for about half the cost, and Helium replaces Hydrogen.
- Use Fable or Astra (`high` or `xhigh`), or Antigravity Carbon (`gemini-4-carbon`) at `high`, only as a long-horizon advisor, when the user asks or names the job.
- On Copilot, Cursor, or another system, preserve the same tiers: strongest model as lead, strong reasoning model for hard work and review, balanced coding model for implementation, fastest model for simple edits.
- Give workers exact file scope, decided policies, acceptance criteria, named tests, and mechanical gates. Escalate unresolved architecture, repeated non-mechanical failures, data integrity, encryption, concurrency, authorization, and other high-risk invariants to the lead model.
- After incorporating an agent's final report, close or remove the agent unless it has a named recurring role and a concrete next task. Do not retain completed agents merely because they might be reused later.

### Instruction scope

- Keep reusable personal preferences in this user-level file.
- Keep repository facts, build commands, architecture, and team conventions in the repository's AGENTS.md.
- Keep tool-specific project files limited to tool-specific deltas. For Claude Code, import AGENTS.md from CLAUDE.md instead of copying the shared rules.

### Prose source and GitHub text

- Use semantic line breaks in Markdown, LaTeX, and other prose source: break at sentence boundaries and, when useful, at clause punctuation. Preserve blank lines for paragraph boundaries.
- Text posted to GitHub (issue and pull-request bodies, comments, reviews, and discussions) is the exception, because GitHub renders every single newline there as a line break. Keep each paragraph and list item on one source line, separate paragraphs with blank lines, and do not insert sentence- or clause-level newlines inside a paragraph.

### Pull requests and CI

- Review each PR at most twice: one full review, then one review of the fix commits only if the findings or fixes were substantial. Never a third round.
- Fix review findings with commits on the same PR branch, pushed once per round. Use a separate fix PR, targeting the PR's head branch, only for a large fix or when that branch blocks direct pushes (one fix PR per round). Never merge before the review returns.
- Give every finding one outcome: fixed, rejected with a reason, or filed as an issue (only for code the PR did not touch). Resolve accepted findings before merging; never defer them to a follow-up PR or the next release.
- Scope CI: trigger on pull requests and pushes to integration branches, path-filter by what each workflow checks, cancel superseded runs, and set job timeouts. Add `[skip ci]` to commits that touch only files no CI job reads. Bump versions inside the PR or at release; a post-merge bot bump carries `[skip ci]`, alone in its push to the integration branch (unless that branch heads a release PR, where the marker silences required checks; then skip inside a gate job), and the same workflow deploys once from the bumped commit. One merge deploys once per environment.
- Every wait has a limit and a next action. Do not re-ask, re-review, or restart a step to get unstuck.

### Delivery discipline

- Make the smallest coherent change, preserve unrelated user work, and verify behavior with the project's real format, lint, type, and test gates.
- Surface unresolved decisions and failed checks explicitly. Do not weaken tests, hide diagnostics, or claim completion while required verification is failing.
