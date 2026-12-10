"""Checks for scripts/gen_docs_reference.py against the real plugin tree.

Real files only: the generator reads this checkout, or a copy of it in a
temporary directory when a test needs to change an input. No mocks.
"""

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "gen_docs_reference.py"
UPDATER = ROOT / "scripts" / "update_model_ids.py"
REFERENCE = ROOT / "docs" / "reference"
TRIGGER_WORDS = re.compile(
    r"\b(use this skill|this skill should be used|triggers on|use when)\b",
    re.IGNORECASE,
)
HEADING = re.compile(r"^#{3,4} (?P<title>.+?) \{#(?P<id>[a-z0-9-]+)\}$", re.MULTILINE)
ABBREVIATION = re.compile(r"\b[A-Z][A-Z0-9]*[A-Z]\b")


def _load_generator() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "gen_docs_reference_under_test", SCRIPT
    )
    assert spec is not None and spec.loader is not None, f"cannot load {SCRIPT}"
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = (
        module  # dataclasses resolve annotations through sys.modules
    )
    spec.loader.exec_module(module)
    return module


gen = _load_generator()


def _run(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        check=False,
        cwd=cwd,
    )


def _copy_repo_inputs(dest: Path) -> Path:
    """Copy the files the generator reads into ``dest`` and return it."""
    for manifest in (".claude-plugin", ".agents", ".github/plugin"):
        shutil.copytree(ROOT / manifest, dest / manifest)
    shutil.copytree(
        ROOT / "plugins",
        dest / "plugins",
        symlinks=True,
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    return dest


def _copy_tracked_repo(dest: Path) -> Path:
    """Copy every tracked file (working-tree content) into a fresh git repository."""
    listed = subprocess.run(
        ["git", "ls-files", "-z"], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.split("\0")
    for name in filter(None, listed):
        source = ROOT / name
        if source.is_file():
            target = dest / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
    subprocess.run(["git", "init", "-q"], cwd=dest, check=True)
    subprocess.run(["git", "add", "-A"], cwd=dest, check=True)
    return dest


def _skill(root: Path, plugin: str, skill: str) -> Path:
    return root / "plugins" / plugin / "skills" / skill / "SKILL.md"


# --------------------------------------------------------------------------- summaries

SKILLS = sorted(ROOT.glob("plugins/*/skills/*/SKILL.md"))


@pytest.mark.parametrize("skill", SKILLS, ids=lambda p: f"{p.parts[-4]}/{p.parts[-2]}")
def test_every_skill_has_a_plain_summary(skill: Path):
    meta = gen.parse_frontmatter(skill)
    metadata = meta.get("metadata")
    assert isinstance(metadata, dict), f"{skill.relative_to(ROOT)}: no metadata map"
    summary = metadata.get("summary", "")
    rel = skill.relative_to(ROOT)
    assert 40 <= len(summary) <= 400, f"{rel}: summary is {len(summary)} characters"
    assert '"' not in summary, f"{rel}: summary quotes a trigger phrase"
    assert not TRIGGER_WORDS.search(summary), (
        f"{rel}: summary reads like a trigger list"
    )
    assert "—" not in summary, f"{rel}: summary uses an em dash"


def test_skill_metadata_is_a_string_map():
    """The Agent Skills ``metadata`` field is a map of string keys to string values."""
    for skill in SKILLS:
        body = gen.FRONTMATTER.match(skill.read_text()).group("body")
        metadata = yaml.safe_load(body)["metadata"]
        assert all(
            isinstance(k, str) and isinstance(v, str) for k, v in metadata.items()
        ), skill


def test_no_agent_or_command_summary_is_a_trigger():
    for plugin in gen.collect(ROOT):
        for item in [*plugin.agents, *plugin.commands]:
            assert not item.summary.lower().startswith("use this"), (
                f"{plugin.name}/{item.name}: summary starts with a trigger ({item.summary!r})"
            )


# --------------------------------------------------------------------------- determinism and --check


def test_generation_is_deterministic(tmp_path: Path):
    assert gen.render(ROOT) == gen.render(ROOT)
    first, second = tmp_path / "first", tmp_path / "second"
    for out in (first, second):
        result = _run("--out", str(out))
        assert result.returncode == 0, result.stderr
    names = sorted(p.name for p in first.iterdir())
    assert names == sorted(p.name for p in second.iterdir())
    for name in names:
        assert (first / name).read_bytes() == (second / name).read_bytes(), name


def test_committed_pages_are_current():
    result = _run("--check")
    assert result.returncode == 0, result.stderr


def test_check_reports_changed_missing_and_extra_pages(tmp_path: Path):
    out = tmp_path / "reference"
    shutil.copytree(REFERENCE, out)
    assert _run("--check", "--out", str(out)).returncode == 0

    (out / "grant.md").write_text((out / "grant.md").read_text() + "\nHand edit.\n")
    (out / "opencite.md").unlink()
    (out / "retired-plugin.md").write_text("# gone\n")
    result = _run("--check", "--out", str(out))
    assert result.returncode == 1
    for name in ("grant.md", "opencite.md", "retired-plugin.md"):
        assert name in result.stderr
    assert "project.md" not in result.stderr
    assert not (out / "opencite.md").exists(), "--check must not write"

    assert _run("--out", str(out)).returncode == 0
    assert not (out / "retired-plugin.md").exists()
    assert _run("--check", "--out", str(out)).returncode == 0


def test_check_detects_a_changed_summary(tmp_path: Path):
    root = _copy_repo_inputs(tmp_path / "repo")
    skill = _skill(root, "presentation", "presentation-builder")
    skill.write_text(
        skill.read_text().replace('  summary: "Creates', '  summary: "Builds', 1)
    )
    result = _run("--check", "--root", str(root), "--out", str(REFERENCE))
    assert result.returncode == 1
    assert "presentation.md" in result.stderr
    assert "project.md" not in result.stderr


# --------------------------------------------------------------------------- failure paths


def _expect_error(root: Path, *fragments: str) -> None:
    result = _run("--check", "--root", str(root), "--out", str(REFERENCE))
    assert result.returncode == 1
    assert "ERROR:" in result.stderr, result.stderr
    for fragment in fragments:
        assert fragment in result.stderr, result.stderr


def test_a_skill_without_a_summary_fails(tmp_path: Path):
    root = _copy_repo_inputs(tmp_path / "repo")
    skill = _skill(root, "opencite", "opencite")
    text = skill.read_text()
    stripped = re.sub(r"\nmetadata:\n  summary: .*", "", text, count=1)
    assert stripped != text
    skill.write_text(stripped)
    _expect_error(root, "plugins/opencite/skills/opencite/SKILL.md", "metadata.summary")


def test_a_non_string_summary_fails(tmp_path: Path):
    root = _copy_repo_inputs(tmp_path / "repo")
    skill = _skill(root, "opencite", "opencite")
    skill.write_text(
        re.sub(
            r"\n  summary: .*",
            "\n  summary:\n    - not\n    - a string",
            skill.read_text(),
            count=1,
        )
    )
    _expect_error(
        root,
        "plugins/opencite/skills/opencite/SKILL.md",
        "'summary' must be a non-empty string",
    )


def test_a_block_scalar_summary_is_read_as_text(tmp_path: Path):
    root = _copy_repo_inputs(tmp_path / "repo")
    skill = _skill(root, "opencite", "opencite")
    summary = gen.parse_frontmatter(skill)["metadata"]["summary"]
    half = len(summary) // 2
    cut = summary.index(" ", half)
    block = f"\n  summary: >-\n    {summary[:cut]}\n    {summary[cut + 1 :]}"
    skill.write_text(
        re.sub(r"\n  summary: .*", lambda _: block, skill.read_text(), count=1)
    )
    # Same text, folded across lines: the generated page does not change.
    result = _run("--check", "--root", str(root), "--out", str(REFERENCE))
    assert result.returncode == 0, result.stderr


def test_a_file_without_frontmatter_fails(tmp_path: Path):
    root = _copy_repo_inputs(tmp_path / "repo")
    command = root / "plugins" / "project" / "commands" / "epic-status.md"
    command.write_text(gen.FRONTMATTER.sub("", command.read_text(), count=1).lstrip())
    _expect_error(
        root, "plugins/project/commands/epic-status.md", "missing YAML frontmatter"
    )


def test_a_non_string_agent_description_fails(tmp_path: Path):
    root = _copy_repo_inputs(tmp_path / "repo")
    agent = root / "plugins" / "grant" / "agents" / "grant-review.md"
    agent.write_text(
        re.sub(r"\ndescription: .*", "\ndescription: 42", agent.read_text(), count=1)
    )
    _expect_error(
        root,
        "plugins/grant/agents/grant-review.md",
        "'description' must be a non-empty string",
    )


def test_a_plugin_missing_a_listed_manifest_fails(tmp_path: Path):
    root = _copy_repo_inputs(tmp_path / "repo")
    (root / "plugins" / "opencite" / ".codex-plugin" / "plugin.json").unlink()
    _expect_error(root, "plugins/opencite/.codex-plugin/plugin.json is missing")


# --------------------------------------------------------------------------- script headers


@pytest.mark.parametrize(
    "source, expected",
    [
        ('"""Do one thing."""\n\nimport os\nprint(os.sep)\n', "Do one thing."),
        (
            '#!/usr/bin/env python3\n"""Do one thing.\n\nMore detail.\n"""\n',
            "Do one thing.",
        ),
        (
            '"""Do one thing\nacross two lines. Then more."""\nx = 1\n',
            "Do one thing across two lines.",
        ),
        ("#!/bin/bash\n#\n# Do one thing.\n# Usage: x\nset -e\n", "Do one thing."),
    ],
)
def test_script_summary_reads_the_first_sentence(
    tmp_path: Path, source: str, expected: str
):
    script = tmp_path / "tool"
    script.write_text(source)
    assert gen.script_summary(script) == expected


def test_script_without_a_header_fails(tmp_path: Path):
    script = tmp_path / "tool.py"
    script.write_text('import sys\nif __name__ == "__main__":\n    sys.exit(0)\n')
    with pytest.raises(gen.ReferenceDataError, match="no header comment or docstring"):
        gen.script_summary(script)


# --------------------------------------------------------------------------- coverage and page content


def _entry_points(directory: Path) -> set[str]:
    names = set()
    for path in directory.glob("*"):
        if not path.is_file() or path.name == "__init__.py":
            continue
        text = path.read_text(errors="replace")
        if text.startswith("#!") or 'if __name__ == "__main__"' in text:
            names.add(path.name)
    return names


def _agent_names(plugin_dir: Path) -> set[str]:
    names = {p.stem for p in plugin_dir.glob("agents/*.md")}
    names |= {p.stem for p in plugin_dir.glob("agents/templates/*.toml")}
    names |= {
        p.name.removesuffix(".agent.md")
        for p in plugin_dir.glob("agents/templates/*.agent.md")
    }
    names |= {p.stem for p in plugin_dir.glob("antigravity/agents/*.md")}
    return names


PLUGIN_DIRS = sorted(p for p in (ROOT / "plugins").iterdir() if p.is_dir())


@pytest.mark.parametrize("plugin_dir", PLUGIN_DIRS, ids=lambda p: p.name)
def test_every_plugin_item_appears_in_its_page(plugin_dir: Path):
    page = (REFERENCE / f"{plugin_dir.name}.md").read_text()
    ids = {m.group("id") for m in HEADING.finditer(page)}
    expected = {f"skill-{p.parent.name}" for p in plugin_dir.glob("skills/*/SKILL.md")}
    expected |= {f"agent-{name}" for name in _agent_names(plugin_dir)}
    expected |= {f"command-{p.stem}" for p in plugin_dir.glob("commands/*.md")}
    script_dirs = [
        plugin_dir / "scripts",
        *plugin_dir.glob("agents/*-scripts"),
        *plugin_dir.glob("skills/*/scripts"),
    ]
    expected |= {
        gen.anchor("script", name) for d in script_dirs for name in _entry_points(d)
    }
    missing = expected - ids
    assert not missing, (
        f"{plugin_dir.name}: missing from docs/reference/{plugin_dir.name}.md: {sorted(missing)}"
    )
    index = (REFERENCE / "index.md").read_text()
    assert f"[{plugin_dir.name}]({plugin_dir.name}.md)" in index


@pytest.mark.parametrize("page", sorted(REFERENCE.glob("*.md")), ids=lambda p: p.name)
def test_headings_have_unique_prefixed_ids(page: Path):
    text = page.read_text()
    ids = [m.group("id") for m in HEADING.finditer(text)]
    assert len(ids) == len(set(ids)), f"{page.name}: duplicate heading ids"
    assert all(
        i.split("-", 1)[0] in {"skill", "agent", "command", "script"} for i in ids
    )
    bare = [
        line
        for line in text.splitlines()
        if re.match(r"^#{3,4} ", line) and "{#" not in line
    ]
    assert not bare, f"{page.name}: headings without an explicit id: {bare}"


def _undefined_abbreviations(text: str) -> list[str]:
    """Abbreviations whose first use on the page is not inside a parenthetical definition."""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    text = re.sub(r"`[^`]*`", "", text)  # code, paths, and commands
    text = re.sub(r"\]\([^)]*\)", "]", text)  # link targets
    text = re.sub(r"\{#[^}]*\}", "", text)
    text = re.sub(r"\b[A-Z]+\.md\b", "", text)  # file names such as AGENTS.md
    seen: set[str] = set()
    undefined = []
    for match in ABBREVIATION.finditer(text):
        token = match.group()
        if token in seen:
            continue
        seen.add(token)
        line = text[text.rfind("\n", 0, match.start()) + 1 : match.start()]
        if line.rfind("(") <= line.rfind(")"):
            undefined.append(token)
    return undefined


@pytest.mark.parametrize("page", sorted(REFERENCE.glob("*.md")), ids=lambda p: p.name)
def test_abbreviations_are_spelled_out_at_first_use(page: Path):
    assert not _undefined_abbreviations(page.read_text()), page.name


def test_agent_pins_come_from_the_files():
    page = (REFERENCE / "project.md").read_text()
    planner = gen.tomllib.loads(
        (ROOT / "plugins/project/agents/templates/phase-planner.toml").read_text()
    )
    assert (
        f"`{planner['model']}` at `{planner['model_reasoning_effort']}` effort" in page
    )
    claude = gen.parse_frontmatter(ROOT / "plugins/project/agents/security-audit.md")
    assert f"`{claude['model']}` at `{claude['effort']}` effort" in page

    review = (
        ROOT / "plugins/project/agents/templates/pr-review-toolkit.toml"
    ).read_text()
    suggested = dict(gen.COMMENTED_SETTING.findall(review))
    assert "model" not in gen.tomllib.loads(review)
    assert (
        f"not pinned (suggested `{suggested['model']}` at `{suggested['model_reasoning_effort']}` effort)"
        in page
    )

    bids = gen.tomllib.loads(
        (
            ROOT / "plugins/neuroinformatics/agents/templates/bids-validator.toml"
        ).read_text()
    )
    assert bids["model"] == "inherit"
    neuro = (REFERENCE / "neuroinformatics.md").read_text()
    assert "inherits the session model" in neuro
    assert "`inherit`" not in neuro


def test_commands_list_their_platforms():
    page = (REFERENCE / "project.md").read_text()
    section = page.split("## Commands", 1)[1].split("## Scripts", 1)[0]
    assert "Codex" not in section, "Codex plugins expose no commands"
    assert "Antigravity (as the `project-cmd-epic-dev` skill)" in section


def test_shadowed_skills_point_at_their_command():
    """A skill hidden from the slash menu with a same-named command says the command runs."""
    for plugin_dir in PLUGIN_DIRS:
        commands = {p.stem for p in plugin_dir.glob("commands/*.md")}
        page = (REFERENCE / f"{plugin_dir.name}.md").read_text()
        for skill_md in plugin_dir.glob("skills/*/SKILL.md"):
            meta = yaml.safe_load(
                gen.FRONTMATTER.match(skill_md.read_text()).group("body")
            )
            name = meta["name"]
            line = f"the [`/{name}`](#command-{name}) command runs instead."
            shadowed = meta.get("user-invocable") is False and name in commands
            assert (line in page) == shadowed, f"{plugin_dir.name}/{name}"


# --------------------------------------------------------------------------- version bumps keep the pages current


def _newer_sol(registry: dict) -> tuple[str, str]:
    current = registry["providers"]["openai"]["families"]["sol"]["current"]
    match = re.fullmatch(r"gpt-(\d+)(?:\.(\d+))?-sol", current)
    assert match, current
    major, minor = int(match.group(1)), int(match.group(2) or 0)
    return current, f"gpt-{major}.{minor + 1}-sol"


def test_model_id_bot_regenerates_the_reference(tmp_path: Path):
    """The model-ids workflow runs ``--apply`` then ``scripts/validate``; the pages must stay current."""
    repo = _copy_tracked_repo(tmp_path / "repo")
    registry = json.loads((repo / "scripts" / "model_registry.json").read_text())
    old_sol, new_sol = _newer_sol(registry)
    listings = {}
    for provider, spec in registry["providers"].items():
        ids = [family["current"] for family in spec["families"].values()]
        if provider == "openai":
            ids.append(new_sol)
        listings[provider] = tmp_path / f"{provider}.json"
        listings[provider].write_text(json.dumps({"data": [{"id": i} for i in ids]}))
    project_page = repo / "docs" / "reference" / "project.md"
    assert old_sol in project_page.read_text()

    env = {k: v for k, v in os.environ.items() if k != "GITHUB_OUTPUT"}
    applied = subprocess.run(
        [
            sys.executable,
            str(repo / "scripts" / "update_model_ids.py"),
            "--apply",
            "--root",
            str(repo),
            *[
                arg
                for p, path in listings.items()
                for arg in ("--from-file", f"{p}={path}")
            ],
        ],
        capture_output=True,
        text=True,
        check=False,
        env=env,
    )
    assert applied.returncode == 0, applied.stderr
    assert "docs/reference/project.md" in applied.stdout

    check = _run("--check", "--root", str(repo))
    assert check.returncode == 0, check.stderr
    page = project_page.read_text()
    assert new_sol in page and old_sol not in page
    version = json.loads(
        (repo / "plugins/project/.claude-plugin/plugin.json").read_text()
    )["version"]
    assert f"Version {version}." in page


@pytest.mark.skipif(
    not (shutil.which("jq") and shutil.which("uv")),
    reason="project-bump-version needs jq and uv",
)
def test_project_bump_version_regenerates_the_reference(tmp_path: Path):
    repo = _copy_tracked_repo(tmp_path / "repo")
    result = subprocess.run(
        [
            "bash",
            str(repo / "plugins/project/scripts/project-bump-version"),
            "opencite",
            "patch",
        ],
        capture_output=True,
        text=True,
        check=False,
        cwd=repo,
    )
    assert result.returncode == 0, result.stderr
    version = json.loads(
        (repo / "plugins/opencite/.claude-plugin/plugin.json").read_text()
    )["version"]
    assert f"Version {version}." in (repo / "docs/reference/opencite.md").read_text()
    check = _run("--check", "--root", str(repo))
    assert check.returncode == 0, check.stderr
