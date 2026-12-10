# Documentation

- Keep docs and README content aligned with the source of truth in manifests,
  skills, agents, and `.rules/`.
- When changing plugin registration, install paths, or capabilities, update:
  - `docs/start-here.md` and `docs/install.md` for install commands; keep the
    `README.md` install block short and in step with them.
  - `docs/plugins/<name>.md` for capability notes, and `docs/guides/` when a
    task workflow changes.
  - `docs/reference/` by running
    `uv run --with pyyaml python scripts/gen_docs_reference.py` (never edit it
    by hand); `./scripts/validate` fails when it is stale.
  - `AGENTS.md` for concise repo guidance (one or two sentences per plugin).
  - `docs/cross-agent-compatibility.md` for researched platform behavior and
    source links.
  - `.rules/cross-agent-compatibility.md` when the policy itself changes.
- Attribute adapted external ideas in README or docs when requested or when the
  implementation is intentionally based on upstream work.
- Prefer links to source files, official docs, and issue references over
  duplicating long procedures.
- Keep examples executable and platform-specific instructions explicit.
- Do not let generated docs drift from the actual manifests or install paths.
