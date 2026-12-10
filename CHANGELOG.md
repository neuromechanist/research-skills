# Changelog

All notable changes to the Research Skills marketplace are documented here.

## [0.17.0] - 2026-12-09

This release onboards Google Antigravity (the `agy` CLI) as a fourth supported surface
beside Claude Code, Codex, and GitHub Copilot CLI (epic #145),
and makes the epic approval default explicit.
Releases 0.16.5 through 0.16.25 are recorded in the GitHub releases.

### Added

- **Project plugin 0.16.0:** headless `agy -p` dispatch recipes
  (`agent-fanout/references/antigravity-dispatch.md`) that pin an exact Gemini family and effort,
  run reviewers in plan mode with narrow read-only allow-lists and workers with accept-edits and gate allow-lists,
  and treat denied actions and pre-tool hook denials as failed runs.
- Native Antigravity agent templates in `plugins/<plugin>/antigravity/agents/` for all eleven plugin agents,
  and the `project-install-agy-agents` installer that copies them into an agy agents directory.
- Antigravity install, user-instruction, rule, and LSP surfaces:
  `agy plugin install https://github.com/neuromechanist/research-skills`,
  `install-user-instructions` targeting `~/.gemini/GEMINI.md`,
  Antigravity coverage in the rules and documentation,
  and Antigravity notes in the `.rules/lsp.md` template.
- Downstream template surfaces from an agy run on a downstream repository:
  an opt-in `.agents/hooks.json` package-manager guardrail template,
  `.agents/skills.json` and plugin slash-command checks in `project-diff-rules`,
  and `HAS_AGY` and `AGY_GIT_WARNING` in `project-preflight`.

### Changed

- The model tier ladder gains an Antigravity column
  (lead Neon `xhigh`, manager Neon `medium`, hard implementation Neon `high`, review Neon `medium`,
  straightforward implementation Hydrogen `high`, brute-force edits Hydrogen `medium`, opt-in frontier Carbon `high`),
  and the mechanical loop manager moves to a separate manager tier at `medium` on every platform.
  The model registry tracks the Gemini families from `agy models` as an optional provider.
- Approving an epic plan (`epic-dev`) or plan pack (`manager-loop`) now also approves phase plans
  and reviewed phase merges into the epic branch;
  the one default ask is before the epic merges into the base branch.
- Every review and QA skill (pr-review-toolkit, security-audit, grant-review, grant-figure-qa,
  paper-review, humanizer, lit-review, figure-qa) gains an Antigravity dispatch bullet.

### Versions

- project 0.16.0, grant 0.6.0, manuscript 0.12.0, figures 0.14.0, neuroinformatics 0.4.0,
  marketplace and `CITATION.cff` 0.17.0.

## [0.16.4] - 2026-09-20

This release consolidates the changes merged after `v0.15.13`, including the
cross-agent runtime work tracked by issues #87, #97, and #98, and the final
cross-agent packaging corrections identified during release review.

### Added

- **Project plugin 0.10.0:** a discoverable `project-preflight` skill and
  read-only probe for the
  repository, worktree, shell, terminal, GitHub CLI, credentials, and native
  agent capability surfaces.
- **Project plugin 0.9.0:** a bounded fresh-context PR review panel with
  explicit risk grouping, reviewer accounting, fallback behavior, and cleanup
  requirements for Codex, Claude Code, and Copilot-compatible workflows.
- **Project plugin 0.9.0:** tracked, agent-agnostic `.memory/` scaffolding,
  initialization and update-rules integration, and documented boundaries
  between memory, analysis, and binding ADRs.
- **Manuscript plugin 0.6.0:** a conservative semantic-line-break wrapper for
  LaTeX, including protected verbatim/comment regions, token-alignment
  validation, optional compilation, and a byte-identical `pdftotext` gate.
- **ML-training plugin 0.1.0:** RunPod provisioning, image, lifecycle,
  monitoring, GPU-selection, job-execution, and independent fleet fan-out
  workflows.
- A shared figures backend, figure bible, theme validation, multi-panel
  composition, OCR-aware QA, JSON verdicts, editor handoff tooling, and an
  explicit Atlas Cloud icon backend.
- Grant readability review guidance and SBIR/STTR writing and review support.

### Changed

- Claude Code, Codex, and GitHub Copilot marketplace and plugin manifests now
  remain synchronized, with portable skill references and tool-specific agent
  shells kept thin.
- Review and delegation guidance now separates design, observation,
  supervision, synthesis, and implementation responsibilities across the
  supported agent surfaces.
- Figure, grant, manuscript, and project documentation and validation contracts
  were updated to match the shipped workflows.
- Project helper scripts now resolve their sibling tools directly, and shared
  instructions use absolute plugin-root paths so Codex and Copilot do not rely
  on a plugin `bin/` directory being injected into `PATH`.

### Fixed

- Hardened figure backend and QA contracts for malformed responses, exit codes,
  OCR-skipped text, finding actions, panel scaling, and duplicate panel
  lettering.
- Removed unsafe raw-LaTeX semantic line-break behavior that could alter escape
  sequences, split verbatim content, or swallow following content after a `%`
  comment.
- Corrected cross-agent skill dispatch and namespacing paths so the same shared
  capability can be discovered without relying on one tool's private layout.

### Verification

- The repository validation gate passed, including the filesystem-backed test
  suite, manifest and skill checks, shell checks, documentation build, and
  strict link validation.
