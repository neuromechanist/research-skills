---
name: update-rules
description: "This skill should be used when the user asks to \"update rules\", \"sync rules\", \"update AGENTS.md\", \"update CLAUDE.md\", \"refresh rules\", \"update project config\", \"sync templates\", \"update vibe rules\", \"check for rule updates\", \"update user rules\", \"update global config\", \"refresh AGENTS.md\", \"refresh CLAUDE.md\", \"sync .rules directory\", \"what's new in templates\", or wants to update existing agent/rules configuration from the latest templates without overwriting customizations."
version: 0.1.1
user-invocable: false
metadata:
  summary: "Updates an existing project's AGENTS.md, CLAUDE.md, `.rules/`, and project memory scaffolding from the latest plugin templates. It previews every change, never overwrites customizations or memory facts, and reports retired rules with their replacements."
---

# Update Rules and Configuration

Update existing AGENTS.md/CLAUDE.md, `.rules/`, and project-memory scaffolding
from the latest plugin templates. Non-destructive: never overwrite user
customizations or memory facts, always preview changes before applying.

## When to Use

- After plugin templates have been updated with new rules or improvements
- When adding a rule file introduced after initial project setup
- When checking if project rules are current with latest best practices
- When checking existing project rules against newer templates. For installing
  or updating user-level instructions across Claude, Codex, Copilot, or Cursor,
  use `install-user-instructions` instead.
- When a user wants to know what changed in the templates since they last synced

## Two Operating Levels

### Project Level (`/update-rules project`)

Update the current project's configuration:

1. **`.rules/` directory sync** -- Compare each template rule file against the project's `.rules/` directory:
   - `MISSING` -- new in templates, not in project. Show purpose and offer to add.
   - `CHANGED` -- exists but differs from template. Show unified diff, suggest merge.
   - `CURRENT` -- matches template. Report as up to date.
   - `CUSTOM` -- user-added rule not in templates. Preserve completely, report.
   - `RETIRED` -- a former template rule that a newer rule replaces (`RULE_RETIRED=<old>:<new>`, for example `serena_mcp.md:lsp.md`). Offer to delete the old file, add the replacement if missing, and update the `.rules/` list in AGENTS.md. Show the old file first; keep it if the user declines.

2. **`.memory/` convention sync** -- Check the template `memory/README.md` and
   `memory/INDEX.md` against the project's `.memory/` directory:
   - `MISSING` -- `.memory/` or a template file is absent; offer to add it.
   - `CHANGED` -- a tracked README or INDEX differs; show a unified diff and
     suggest a merge.
   - `CURRENT` -- the template file matches exactly.
   - Any other Markdown files are project observations; preserve them
     completely and never replace them with a template.

3. **`AGENTS.md` section comparison** -- Extract H2 headers from both template and project AGENTS.md. Identify missing sections. For matching sections, compare content and suggest updates. Preserve all project-specific customizations (replaced placeholders, custom guidelines, architecture maps). If the project only has CLAUDE.md, offer to migrate shared content into AGENTS.md and leave CLAUDE.md as the Claude adapter.

4. **Antigravity surfaces** -- Antigravity (`agy`) loads `AGENTS.md` and
   scans `.agents/skills/`, but not Claude locations. From the script output:
   - `AGY_SKILLS_UNLISTED=<dir>` -- a `.claude/skills/` or
     `.claude/plugins/<p>/skills/` directory with skills that agy does not
     see. Propose a root `.agents/skills.json` that lists it, so agy discovers
     the skills without copies:
     `{"entries": [{"path": "<dir>"}]}` (relative paths resolve against the
     repository root; each entry is scanned one level deep). When
     `HAS_AGY_SKILLS_JSON=true`, propose adding only the missing entry to the
     existing file. `AGY_SKILLS_LISTED=<dir>` is already covered.
   - `AGENTS_SLASH_COMMAND=<line>:<command>` -- `AGENTS.md` names a Claude
     plugin slash command, which agy, Codex, and Copilot do not resolve.
     Propose the portable rewrite: `/project:epic-dev` becomes "the
     `project:epic-dev` skill". Keep host slash syntax only in `CLAUDE.md`.
   - `HAS_AGY_HOOKS=false` -- mention the opt-in guardrail template
     (`templates/agents/hooks.json` plus
     `templates/agents/hooks/deny-package-managers.sh`, copied to `.agents/`)
     only if the project uses agy, as a best-effort guardrail against accidental use rather than a security boundary; never add it unasked. When
     `HAS_AGY_HOOKS=true`, the file belongs to the project: preview a merge,
     never overwrite it.

5. **What gets compared:**
   - Template `rules/*.md` vs `.rules/*.md`
   - Template `memory/*.md` vs `./.memory/*.md`, while preserving project fact files
   - Claude skill directories vs `.agents/skills.json` entries, AGENTS.md slash commands, and `.agents/hooks.json` presence (Antigravity)
   - Template `AGENTS.md` sections vs `./AGENTS.md` sections (script emits `PROJECT_SECTION_SOURCE=agents|claude` so a CLAUDE.md fallback is never silently treated as AGENTS.md)
   - The CLAUDE.md adapter check is performed as an LLM read step (verify it begins with `@AGENTS.md` and contains only Claude-specific additions), not part of the script output

### User Level (`/update-rules user`)

Delegate to `install-user-instructions`. That skill detects and asks which of
Claude Code, Codex, GitHub Copilot CLI, Cursor, and Antigravity the user wants to configure,
previews non-destructive managed-block changes, and prevents general defaults
from being copied into downstream projects. Do not silently interpret `user`
as Claude-only.

## Comparison Workflow

### Step 1: Run Comparison Script

Run the bundled `<project-plugin-root>/scripts/project-diff-rules <level>` helper by absolute path.
`<project-plugin-root>` is the project plugin directory that holds `skills/`, `scripts/`, and `templates/`:
the parent of the `skills/` directory that contains this skill, which is `../..` from this `SKILL.md`'s folder.
Confirm it with `test -x <project-plugin-root>/scripts/project-preflight`;
if that fails, report the path you resolved and stop.
Plugin helpers are not on `PATH`, so call them by absolute path.
The script outputs KEY=VALUE pairs categorizing each rule file and listing section headers from both sources.

### Step 2: Read and Analyze

For project level:
- Read each `RULE_CHANGED` file from both template and project to understand the differences
- Read AGENTS.md from both sources to compare sections
- Read CLAUDE.md to verify it imports AGENTS.md with `@AGENTS.md` and contains only Claude-specific additions
- Run `diff --unified "<project-plugin-root>/templates/claude/rules/<file>" ".rules/<file>"` for each changed rule
- Read each missing or changed memory template and run `diff --unified "<project-plugin-root>/templates/memory/<file>" ".memory/<file>"` when the project file exists. Treat project fact files as user content, not template drift.

For user level, stop this comparison workflow and use
`install-user-instructions`. Read only the selected systems' targets and
platform reference after the user chooses them.

### Step 3: Present Update Plan

Present a numbered list of proposed changes. Each change marked as:
- `[ADD]` -- New content to add
- `[UPDATE]` -- Existing content to modify
- `[REMOVE]` -- Retired rule file to delete (only for `RULE_RETIRED`)
- `[INFO]` -- No change needed, already current

Show preview of what will change for each item. Ask user to confirm which changes to apply. Never apply changes without confirmation.

### Step 4: Apply Approved Changes

- For existing files: use Edit tool for surgical modifications. Use Write only when the user explicitly approves replacing a file with the template version.
- For new .rules/ files: use Write to create them (safe, creating new file).
- For missing `.memory/` or template memory files: create only the missing
  directory/files. Never overwrite an existing memory fact or customized
  README/INDEX; merge a changed template only after explicit approval.
- For AGENTS.md sections: use Edit to insert or update specific sections.
- For CLAUDE.md: use Edit to keep the adapter import (`@AGENTS.md`) and preserve Claude-only additions.
- For `.agents/skills.json`: create it only when absent; otherwise add the approved entries with Edit and keep every existing entry.
- For slash-command lines in AGENTS.md: rewrite only the approved lines with Edit.
- For retired rules: delete the old `.rules/` file only after the user approved its `[REMOVE]` item.

### Step 5: Verify

Run the bundled `<project-plugin-root>/scripts/project-diff-rules <level>` helper
again to confirm all approved changes were applied.
No `RULE_RETIRED` line should remain except for files the user chose to keep.

## Non-Destructive Guarantees

- NEVER overwrite a file without showing the diff first
- NEVER remove user-added content (custom rules, custom sections, custom guidelines)
- Delete a `RULE_RETIRED` rule file only after showing it and getting explicit approval; it is a former template file, not user-added content
- NEVER replace project-specific values (project name, tech stack, architecture) with template placeholders
- ALWAYS use Edit for existing files when merging selective changes. Write is acceptable only for new rule files or when the user explicitly approves replacing a file with the template version.
- For changed .rules/ files, present three options: (a) accept template version, (b) merge specific changes, (c) skip

## Distinguishing Template Improvements from User Customizations

For rule files: if the user has not modified the rule since init, it matches an older template version. The diff shows what the template improved. If the user customized it, the diff shows both template changes AND user changes; present both clearly and let the user decide.

For AGENTS.md: sections that still contain `{{PLACEHOLDERS}}` were never customized. Sections with replaced placeholders contain user-specific content. Template-originated content (like the "[NEVER DO THIS]" list) can be compared item-by-item.

## Additional Resources

### Reference Files

- **`references/section-mapping.md`** -- Legacy Claude user-file mapping kept
  for older installations. New cross-agent user setup belongs to
  `install-user-instructions`.
