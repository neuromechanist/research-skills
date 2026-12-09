# {{PROJECT_NAME}} Instructions

## Project Context
**Purpose:** [Brief description of what you're building]
**Tech Stack:** [Languages, frameworks, key dependencies]
**Architecture:** [Key design decisions]

## Architecture Map
```
src/
├── core/          # [Purpose]
├── api/           # [Purpose]
├── models/        # [Purpose]
├── utils/         # [Purpose]
└── tests/         # Real tests only
```

## Environment Setup
```bash
# Python projects
uv sync          # Install dependencies
uv run pytest    # Run tests

# JS/TS projects
bun install      # Install dependencies
bun test         # Run tests
```

## Development Workflow
1. **Check context:** Review .context/plan.md for current tasks
2. **Understand deeply:** Check .context/ideas.md for design decisions
3. **Research if needed:** Update .context/research.md with findings
4. **Branch:** `gh issue develop <issue-number>`
5. **Code:** Follow patterns (see .rules/ for standards)
6. **Test:** Real data only (see .rules/testing.md)
7. **Document failures:** Log in .context/scratch_history.md immediately
8. **Commit:** Atomic, <50 chars, no emojis
9. **PR:** Reference context and issue
10. **Code review:** At most one full and one delta review, fixes on the same branch, then merge (see .rules/code_review.md)

## [CRITICAL] Core Principles - Never Compromise

### [FUNDAMENTAL] NO MOCKS - Test Reality Only
- Use real data or skip tests entirely
- Docker for test databases
- Ask user for sample data if needed
**Details:** .rules/testing.md

### Commits & Git
- Atomic commits, focused changes
- Messages <50 chars, no emojis, no AI attribution
- Feature branches for multi-step work
**Details:** .rules/git.md

### No Technical Debt Carried Forward
- Address ALL PR review findings in at most two review rounds
- Only skip genuine false positives or intended design choices
- Replace, don't deprecate
**Details:** .rules/code_review.md

### Documentation
- Examples > explanations
- README gets someone running in <5 minutes
**Details:** .rules/documentation.md

## [NEVER DO THIS]
- Never use mocks, stubs, or fake data in tests
- Never use `pip`, `conda`, or `virtualenv`; use UV for Python
- Never use `npm` or `npx`; use Bun for JS/TS
- Never commit secrets, .env files, or credentials
- Never leave empty catch blocks or silent failures
- Never add backward-compatibility shims; replace directly
- Never add TODO without a linked issue
- Never write Claude slash commands in shared rules; name the skill portably ("the `project:epic-dev` skill"), because Antigravity, Codex, and Copilot do not resolve Claude commands

## Think Like a Senior Developer
- Keep the big picture in mind
- Ask: "Will this prevent a 3am wake-up call?"
- Document learnings in .context/scratch_history.md
- Extract patterns (3+ uses) into rules
**See:** .rules/self_improve.md for learning process

## [REFERENCE] Rules Directory

### Core Standards
- `.rules/testing.md` - Complete NO MOCK policy
- `.rules/self_improve.md` - Learning from projects
- `.rules/documentation.md` - MkDocs setup
- `.rules/code_review.md` - PR review toolkit and checklist

### Language & Tools
- `.rules/python.md` - UV, ruff, ty
- `.rules/ci_cd.md` - GitHub Actions setup
- `.rules/{{framework}}.md` - Framework patterns

### Code Intelligence
- `.rules/lsp.md` - Language Server Protocol (LSP) code intelligence per agent (Claude Code plugins, Copilot CLI configuration, text-based fallback for Codex); ask before installing

## Context Files
- `.context/plan.md` - Current tasks and phases
- `.context/research.md` - Technical explorations
- `.context/ideas.md` - Design concepts
- `.context/scratch_history.md` - Failed attempts

## Project Memory

- `.memory/` is the tracked, cross-agent store for durable operational observations.
- Keep one fact per Markdown file with `name`, `description`, `type`, `recorded`, and `revalidate_after` frontmatter; add a one-line hook to `.memory/INDEX.md`.
- `.context/decisions/` contains binding Architecture Decision Records, `.context/` contains non-binding analysis and plans, and `.memory/` contains non-binding observations. Promote a memory to an ADR when it encodes a choice; never treat a memory as policy.
- Correct or delete a memory when it becomes false. Never store secrets, tokens, credentials, private transcripts, customer data, personal data, or information about a named individual.

## Quick Commands
```bash
# Python
uv run pytest tests/ --cov       # Run tests
uv run ruff check --fix . && uv run ruff format .  # Lint + format

# JS/TS
bun test                         # Run tests
bun run biome check --fix .      # Lint + format

# Docs
uv run mkdocs serve              # Build docs
```

## Project-Specific Guidelines
[Add custom requirements here]
[Team conventions]
[Special considerations]

---
Remember: You're building maintainable systems, not just writing code.
Check .rules/ for detailed guidance on any topic.
