"""Checks for scripts/gen_docs_reference.py against the real plugin tree.

Real files only: the generator reads this checkout, or a copy of it in a
temporary directory when a test needs to change an input. No mocks.
"""

import importlib.util
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "gen_docs_reference.py"
REFERENCE = ROOT / "docs" / "reference"
TRIGGER_WORDS = re.compile(
    r"\b(use this skill|this skill should be used|triggers on|use when)\b",
    re.IGNORECASE,
)


def _load_generator():
    spec = importlib.util.spec_from_file_location(
        "gen_docs_reference_under_test", SCRIPT
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = (
        module  # dataclasses resolve annotations through sys.modules
    )
    spec.loader.exec_module(module)
    return module


gen = _load_generator()


def _run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def _copy_repo_inputs(dest: Path) -> Path:
    """Copy the files the generator reads into ``dest`` and return it."""
    for manifest in (".claude-plugin", ".agents", ".github/plugin"):
        shutil.copytree(ROOT / manifest, dest / manifest)
    shutil.copytree(ROOT / "plugins", dest / "plugins", symlinks=True)
    return dest


SKILLS = sorted(ROOT.glob("plugins/*/skills/*/SKILL.md"))


@pytest.mark.parametrize("skill", SKILLS, ids=lambda p: f"{p.parts[-4]}/{p.parts[-2]}")
def test_every_skill_has_a_plain_summary(skill: Path):
    meta = gen.parse_frontmatter(skill)
    metadata = meta.get("metadata")
    assert isinstance(metadata, dict), f"{skill.relative_to(ROOT)}: no metadata map"
    summary = metadata.get("summary", "")
    assert 40 <= len(summary) <= 400, (
        f"{skill.relative_to(ROOT)}: summary is {len(summary)} characters"
    )
    assert '"' not in summary, (
        f"{skill.relative_to(ROOT)}: summary quotes a trigger phrase"
    )
    assert not TRIGGER_WORDS.search(summary), (
        f"{skill.relative_to(ROOT)}: summary reads like a trigger list"
    )
    assert "—" not in summary, f"{skill.relative_to(ROOT)}: summary uses an em dash"


def test_skill_metadata_parses_as_yaml_string_map():
    """The Agent Skills ``metadata`` field is a map of string keys to string values."""
    yaml = pytest.importorskip("yaml")
    for skill in SKILLS:
        body = gen.FRONTMATTER.match(skill.read_text()).group("body")
        metadata = yaml.safe_load(body)["metadata"]
        assert all(
            isinstance(k, str) and isinstance(v, str) for k, v in metadata.items()
        ), skill
        assert (
            metadata["summary"] == gen.parse_frontmatter(skill)["metadata"]["summary"]
        ), skill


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


def test_check_fails_when_a_skill_lacks_a_summary(tmp_path: Path):
    root = _copy_repo_inputs(tmp_path / "repo")
    skill = root / "plugins" / "opencite" / "skills" / "opencite" / "SKILL.md"
    text = skill.read_text()
    stripped = re.sub(r"\nmetadata:\n  summary: .*", "", text, count=1)
    assert stripped != text
    skill.write_text(stripped)
    result = _run("--check", "--root", str(root), "--out", str(REFERENCE))
    assert result.returncode == 1
    assert "plugins/opencite/skills/opencite/SKILL.md" in result.stderr
    assert "metadata.summary" in result.stderr


def test_check_detects_a_changed_summary(tmp_path: Path):
    root = _copy_repo_inputs(tmp_path / "repo")
    skill = (
        root
        / "plugins"
        / "presentation"
        / "skills"
        / "presentation-builder"
        / "SKILL.md"
    )
    skill.write_text(
        skill.read_text().replace('  summary: "Creates', '  summary: "Builds', 1)
    )
    result = _run("--check", "--root", str(root), "--out", str(REFERENCE))
    assert result.returncode == 1
    assert "presentation.md" in result.stderr
    assert "project.md" not in result.stderr


def _agent_names(plugin_dir: Path) -> set[str]:
    names = {p.stem for p in plugin_dir.glob("agents/*.md")}
    names |= {p.stem for p in plugin_dir.glob("agents/templates/*.toml")}
    names |= {
        p.name.removesuffix(".agent.md")
        for p in plugin_dir.glob("agents/templates/*.agent.md")
    }
    names |= {p.stem for p in plugin_dir.glob("antigravity/agents/*.md")}
    return names


@pytest.mark.parametrize(
    "plugin_dir",
    sorted(p for p in (ROOT / "plugins").iterdir() if p.is_dir()),
    ids=lambda p: p.name,
)
def test_every_plugin_item_appears_in_its_page(plugin_dir: Path):
    page = (REFERENCE / f"{plugin_dir.name}.md").read_text()
    headings = set(re.findall(r"^### (.+)$", page, re.MULTILINE))
    expected = {
        gen.parse_frontmatter(p)["name"] for p in plugin_dir.glob("skills/*/SKILL.md")
    }
    expected |= _agent_names(plugin_dir)
    expected |= {f"/{p.stem}" for p in plugin_dir.glob("commands/*.md")}
    expected |= {p.name for p in (plugin_dir / "scripts").glob("*") if p.is_file()}
    missing = expected - headings
    assert not missing, (
        f"{plugin_dir.name}: missing from docs/reference/{plugin_dir.name}.md: {sorted(missing)}"
    )
    index = (REFERENCE / "index.md").read_text()
    assert f"[{plugin_dir.name}]({plugin_dir.name}.md)" in index


def test_agent_pins_come_from_the_files():
    page = (REFERENCE / "project.md").read_text()
    assert "| Codex | [`plugins/project/agents/templates/phase-planner.toml`]" in page
    planner = gen.tomllib.loads(
        (ROOT / "plugins/project/agents/templates/phase-planner.toml").read_text()
    )
    assert (
        f"`{planner['model']}` at `{planner['model_reasoning_effort']}` effort" in page
    )
    claude = gen.parse_frontmatter(ROOT / "plugins/project/agents/security-audit.md")
    assert f"`{claude['model']}` at `{claude['effort']}` effort" in page


def test_commands_list_their_platforms():
    page = (REFERENCE / "project.md").read_text()
    section = page.split("## Commands", 1)[1].split("## Scripts", 1)[0]
    assert "Codex" not in section, "Codex plugins expose no commands"
    assert "Antigravity (as the `project-cmd-epic-dev` skill)" in section
