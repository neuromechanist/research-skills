# Contributing

## Versioning

- Each plugin has independent versioning in its own `plugin.json`.
- Adding a skill to an existing plugin is a plugin minor bump; compatible
  updates to existing capabilities are plugin patch bumps.
- Adding a new plugin is a marketplace minor bump (`0.x.0`).
- Adding or updating a skill within an existing plugin is a marketplace patch bump (`0.x.y`).
- `plugins/project/scripts/project-bump-version` keeps Claude, Codex, Copilot, and
  marketplace declarations synchronized for ordinary version bumps. A skill
  added within an existing plugin uses the helper's cascading marketplace
  patch bump.

## Releases and citation

- The marketplace version lives in `.claude-plugin/marketplace.json` and `.github/plugin/marketplace.json` (the Codex `.agents/plugins/marketplace.json` carries no top-level version).
- GitHub release tags mirror the marketplace top-level version: marketplace `<version>` gets tag `v<version>`, not a separately incrementing release sequence.
- CI fails a pull request that changes a plugin (anything under `plugins/<name>/` except its `tests/`) without raising that plugin's version and the marketplace top-level version (`scripts/check_version_bump.py`; run it locally with `--base origin/main`). A new plugin needs only the marketplace bump.
- Releases are automatic. When a merge to `main` changes `.claude-plugin/marketplace.json` and `v<version>` does not exist yet, `.github/workflows/release.yml` creates the tag and GitHub release (with generated notes). A version that is not higher than the latest tag fails the run. Do not tag by hand.
- Bump `CITATION.cff` (`version`, `date-released`) in the same PR as the marketplace bump; `tests/test_marketplace_integrity.py` fails when it drifts.
- The repository is archived to Zenodo on every GitHub release, minting a versioned DOI under a stable concept DOI. When the marketplace version bumps for a release, `CITATION.cff`'s `version` and `date-released` fields get bumped alongside it. `.zenodo.json` carries no version, because Zenodo takes it from the release tag; its descriptive fields (title, description, creators, keywords, license) stay in step with `CITATION.cff`.
- The concept DOI (in `CITATION.cff`'s `doi:` field and the README badge) is stable across versions and does not change.

## Changelog

`CHANGELOG.md` at the repository root records each release, newest first, and is also published as the [Changelog](changelog.md) page.

- Add the entry in the PR that merges an epic branch or `dev` into `main` with a marketplace version bump, under a heading of the form `## [X.Y.Z] - YYYY-MM-DD` that matches the marketplace version and the release date.
- Open the entry with a short paragraph naming the epics or issues it covers, then group the changes under `### Added`, `### Changed`, and `### Fixed` as they apply, add an optional `### Verification` section for the gates that passed, and end with a `### Versions` list of the plugin versions, the marketplace version, and `CITATION.cff`.
- Prefix a change with its plugin and version (for example **Project plugin 0.16.0:**) when it belongs to one plugin, and say what a user sees, not how the code moved.
- Patch releases merged in between do not get their own entry; they are covered by one sentence in the next entry, such as "Releases 0.16.5 through 0.16.25 are recorded in the GitHub releases."
- The `pr-review-toolkit` seam review checks the changelog against what actually landed before an epic merges, so keep it true as phases merge.

## Development conventions

- Detailed project rules live in `.rules/`; check the relevant rule file before changing manifests, skills, agents, tests, CI, or language tooling.
- Use [Bun](https://bun.sh/) for JavaScript/TypeScript work; see `.rules/javascript.md`.
- Use [UV](https://docs.astral.sh/uv/) for Python work (this docs site included); see `.rules/python.md`.
- No mocks in tests; see `.rules/testing.md`.
- No emojis in commits or code; see `.rules/git.md`.

## Run the contributor validation gate

Run the same deterministic gate used by pull-request CI before opening a PR:

```bash
./scripts/validate
```

It runs, in order:

1. `bash -n` syntax checks on every file in `plugins/project/scripts/` and every `*.sh` file under `plugins/`.
2. The repository test suite in `tests/` (manifest, skill, installer, routing, and documentation-wording checks).
3. The figures plugin tests in `plugins/figures/tests/` (theme, image backend, prompting, composition, and QA scripts).
4. The `svg-primitives` end-to-end tests in `plugins/figures/skills/svg-primitives/tests/`, which render real SVGs and parse them back from disk.
5. `uv run --with pyyaml python scripts/gen_docs_reference.py --check`, which fails when the generated [reference pages](reference/index.md) are stale.
6. `uv sync --group docs` and `uv run mkdocs build --strict` for this site.

Each pytest run gets its dependencies from `uv run --with`, so no project environment is needed beyond the docs group.
Other plugin-local tests, if a plugin adds them, run only when added to `scripts/validate`.
The Validation workflow runs the same script on pull requests into `main`, followed by the version-bump check;
the separate CI typo job uses `typos`, so install and run it locally when changing substantial prose.

## Skill summaries and the generated reference

The [Reference](reference/index.md) pages are generated from the plugin files by `scripts/gen_docs_reference.py`; do not edit `docs/reference/` by hand.

- Give every new skill a `metadata.summary` in its `SKILL.md` frontmatter, next to `name` and `description`:

  ```yaml
  metadata:
    summary: "One or two plain sentences: what the skill does and what it produces."
  ```

- Write the summary from the skill's body, not its trigger list: present tense, no quoted trigger phrases, no marketing, American English, no em dashes, and every abbreviation spelled out on first use within the summary.
  Keep it between 40 and 400 characters; `tests/test_gen_docs_reference.py` enforces these rules.
- Agents and commands need no extra key.
  An agent's summary is the first sentence of its description, taken from the Claude agent, then the Codex, Copilot, or Antigravity template, in that order, so write that first sentence in the third person ("Audits ..."), not as a trigger ("Use this agent ..."); a command's summary is its description.
- A helper script is any file with a shebang or a `__main__` block directly inside `plugins/<p>/scripts/`, `plugins/<p>/agents/*-scripts/`, or `plugins/<p>/skills/<s>/scripts/` (scaffolding templates such as `templates/` files are not listed); its summary is the first sentence of its header comment or module docstring, so give every new script one.
- Write summaries, agent first sentences, and script headers so that every abbreviation is spelled out at its first use on the generated page.
- After changing any skill, agent, command, helper script, or manifest, regenerate the pages and commit them with the change:

  ```bash
  uv run --with pyyaml python scripts/gen_docs_reference.py
  ```

- The pages print plugin versions, so any manual version bump also needs `uv run --with pyyaml python scripts/gen_docs_reference.py`.
  `plugins/project/scripts/project-bump-version` and the model id updater (`scripts/update_model_ids.py --apply`) regenerate the pages themselves.

## Cross-agent compatibility

Any plugin update must check Claude Code, Codex, GitHub Copilot CLI, and Antigravity manifests and install paths together; see [Cross-Agent Compatibility](cross-agent-compatibility.md) for the researched registration paths, and `.rules/cross-agent-compatibility.md` for the update policy itself.

## Building these docs locally

```bash
uv sync --group docs
uv run mkdocs serve   # http://127.0.0.1:8000/
uv run mkdocs build --strict
```

CI builds this site with `mkdocs build --strict` on every pull request that touches `docs/**`, `mkdocs.yml`, `pyproject.toml`, `CHANGELOG.md` (included in the [Changelog](changelog.md) page), the docs workflow, or any input of the generated reference (the marketplace manifests, plugin manifests, `SKILL.md` files, agents, commands, Antigravity templates, helper scripts, and `scripts/gen_docs_reference.py`),
and deploys it to the `gh-pages` branch on every push to `main` that touches the same paths.
Run `mkdocs build --strict` locally before pushing; it fails on any broken nav entry, link, anchor, or image path, which is the easiest way to catch a typo'd path.

## The docs drift gate

Three checks fail a pull request when the docs fall behind the code; `./scripts/validate` runs all three, and the Documentation workflow runs the last two.

- `tests/test_docs_coverage.py` fails when a plugin in `.claude-plugin/marketplace.json` lacks its `docs/plugins/<name>.md` or `docs/reference/<name>.md` page, either page is missing from the `Plugins` or `Reference` nav list, a plugin page does not link to its reference page, the home page plugin table has no row for it, a guide in `docs/guides/` is missing from `nav.Guides`, or a nav entry points at a missing file.
  Fix it by adding the page, link, row, or nav entry it names (see [Adding to these docs](#adding-to-these-docs)).
  `tests/test_gen_docs_reference.py` separately fails when a skill, agent, command, or helper script is missing from its reference page.
- `scripts/gen_docs_reference.py --check` fails when `docs/reference/` no longer matches the plugin files.
  Fix it by running `uv run --with pyyaml python scripts/gen_docs_reference.py` and committing the result.
- `mkdocs build --strict` fails on a broken link, a link to a missing anchor, an absolute link, or a page under `docs/` that is not in the nav, because the `validation` block in `mkdocs.yml` turns each of these into a warning and strict mode aborts on warnings.
  Fix the link or anchor it names, or add the page to the nav.

The [seam review](reference/project.md#skill-pr-review-toolkit) of an epic also checks that the site, guides, reference, `AGENTS.md`, and README describe what the epic shipped.

## Adding to these docs

A new plugin gets a page at `docs/plugins/<name>.md` following the same skeleton every existing plugin page uses, in this order:

1. `# Title` and a one-paragraph intro: what the plugin does, in plain terms, what it is for, and a link to its task guide under `docs/guides/` when one exists.
2. All of the plugin's workflow sections, one to four of them, each pairing a short explanation with one diagram, if a diagram exists that illustrates that workflow well. Not every section needs one; `presentation.md` has none.
3. `## Skills`, after every workflow section, not interleaved with them: every skill in the plugin, one bullet each, one line of accurate description, with the skill name linked to its reference entry (`../reference/<plugin>.md#skill-<name>`); per-skill detail belongs in the reference, not on the plugin page. Take the facts from the skill's own `SKILL.md` (its frontmatter and body are the source of truth), and treat the plugin page as the canonical prose; `README.md` summarizes the plugin pages, not the other way around. Agents go in the next step, never as skill bullets.
4. `## Agents` (optional): the plugin's agents, linked to their reference entries (`#agent-<name>`), and how each platform runs them, for plugins that ship any. Plugin-specific sections, such as `## Commands`, `## Configuration`, or `## Helper scripts` (linked with `#command-<name>` and `#script-<name>`), follow it.
5. `## Try it`: a fenced code block of 2-4 realistic example prompts (or commands, for `project`), matching what the skills actually do.
6. `## Learn more`: a link to the matching [Agentic Research Course](https://courses.osc.earth/agentic-research/) week, if one exists; otherwise say so plainly (see `presentation.md`).

A new plugin needs three things in docs: its `docs/plugins/<name>.md` page, its generated `docs/reference/<name>.md` page (run `uv run --with pyyaml python scripts/gen_docs_reference.py` once the plugin is listed in `.claude-plugin/marketplace.json`), and manual `mkdocs.yml` nav entries under both `Plugins` and `Reference`; nav entries are not auto-discovered.

A task guide goes in `docs/guides/<job>.md` and in `nav.Guides`: who it is for and what you get, prerequisites, the steps as sample prompts with what the agent does at each, how to check the result, common problems, per-platform differences where they matter, and links to the plugin page and reference entries.
Take every claim from the skills' `SKILL.md` bodies and `references/`.

New diagrams go in `docs/assets/diagrams/` as flat files (no subfolders) and get referenced with a path relative to the current page's depth: `assets/diagrams/foo.svg` from a top-level page like `index.md`, `../assets/diagrams/foo.svg` from a page under `docs/plugins/`. `mkdocs build --strict` catches a wrong relative depth immediately.

If a diagram is reused from an external repo (as the current set is, from `agentic-research-course`), copy it rather than symlinking, since a separate repo's files aren't guaranteed to stay at that path, and caption it based on what it actually depicts, not what the surrounding prose would like it to depict. When no existing diagram fits a new section well, prose-only is preferable to a mismatched image.
