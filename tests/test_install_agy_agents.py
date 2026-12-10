"""Real-process tests for plugins/project/scripts/project-install-agy-agents.

Each test runs the real script against a temporary HOME whose
`.gemini/config/plugins/` tree holds copies of the repository's own
`antigravity/agents/` templates, laid out the way `agy plugin install` leaves them.
"""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PLUGINS_DIR = ROOT / "plugins"
SCRIPT = PLUGINS_DIR / "project" / "scripts" / "project-install-agy-agents"
MARKER = "<!-- installed by research-skills project-install-agy-agents -->"
TEMPLATES = sorted(PLUGINS_DIR.glob("*/antigravity/agents/*.md"))
NAMES = sorted(path.name for path in TEMPLATES)


@pytest.fixture
def home(tmp_path: Path) -> Path:
    """A fake HOME with every plugin's templates installed as agy would copy them."""
    home = tmp_path / "home"
    for template in TEMPLATES:
        plugin = template.parents[2].name
        dest = (
            home
            / ".gemini"
            / "config"
            / "plugins"
            / plugin
            / "antigravity"
            / "agents"
            / template.name
        )
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(template, dest)
    return home


def _run(
    home: Path, *args: str, cwd: Path | None = None
) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "HOME": str(home)}
    return subprocess.run(
        [str(SCRIPT), *args],
        cwd=cwd or home,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def _user_agents(home: Path) -> Path:
    return home / ".gemini" / "config" / "agents"


def test_templates_exist():
    assert len(TEMPLATES) == 11, [str(p.relative_to(ROOT)) for p in TEMPLATES]


def test_user_install_copies_every_template_with_marker_after_frontmatter(home: Path):
    result = _run(home)
    assert result.returncode == 0, result.stderr
    assert "installed=11 updated=0 unchanged=0 skipped-unowned=0" in result.stdout
    target = _user_agents(home)
    assert sorted(p.name for p in target.iterdir()) == NAMES
    for template in TEMPLATES:
        installed = (target / template.name).read_text()
        lines = installed.splitlines()
        assert lines[0] == "---"
        closing = lines.index("---", 1)
        assert lines[closing + 1] == MARKER
        without_marker = "\n".join(lines[: closing + 1] + lines[closing + 2 :]) + "\n"
        assert without_marker == template.read_text()


def test_rerun_is_idempotent(home: Path):
    assert _run(home).returncode == 0
    before = {p.name: p.read_text() for p in _user_agents(home).iterdir()}
    result = _run(home)
    assert result.returncode == 0, result.stderr
    assert "installed=0 updated=0 unchanged=11 skipped-unowned=0" in result.stdout
    assert {p.name: p.read_text() for p in _user_agents(home).iterdir()} == before


def test_owned_file_with_stale_content_is_updated(home: Path):
    assert _run(home).returncode == 0
    target = _user_agents(home) / "humanizer.md"
    target.write_text(target.read_text() + "\nlocal drift\n")
    result = _run(home)
    assert result.returncode == 0, result.stderr
    assert "installed=0 updated=1 unchanged=10 skipped-unowned=0" in result.stdout
    assert "local drift" not in target.read_text()


def test_unowned_file_is_never_overwritten_without_force(home: Path):
    target = _user_agents(home)
    target.mkdir(parents=True)
    unowned = target / "paper-review.md"
    unowned.write_text(
        "---\nname: paper-review\ndescription: mine\n---\nmy own agent\n"
    )
    result = _run(home)
    assert result.returncode == 0, result.stderr
    assert "skipped-unowned  paper-review.md" in result.stdout
    assert "installed=10 updated=0 unchanged=0 skipped-unowned=1" in result.stdout
    assert unowned.read_text().endswith("my own agent\n")

    forced = _run(home, "--force")
    assert forced.returncode == 0, forced.stderr
    assert "installed=0 updated=1 unchanged=10 skipped-unowned=0" in forced.stdout
    assert MARKER in unowned.read_text()


def test_dry_run_writes_nothing(home: Path):
    result = _run(home, "--dry-run")
    assert result.returncode == 0, result.stderr
    assert "would install  pr-review-toolkit.md" in result.stdout
    assert "Dry run, nothing written: install=11" in result.stdout
    assert not (home / ".gemini" / "config" / "agents").exists()


def test_project_scope_installs_into_repository_root(home: Path, tmp_path: Path):
    repo = tmp_path / "repo"
    sub = repo / "src" / "pkg"
    sub.mkdir(parents=True)
    subprocess.run(["git", "init", "--quiet", str(repo)], check=True)
    result = _run(home, "--scope", "project", cwd=sub)
    assert result.returncode == 0, result.stderr
    assert sorted(p.name for p in (repo / ".agents" / "agents").iterdir()) == NAMES
    assert not _user_agents(home).exists()


def test_source_option_installs_only_that_directory(home: Path):
    source = PLUGINS_DIR / "grant" / "antigravity" / "agents"
    result = _run(home, "--source", str(source))
    assert result.returncode == 0, result.stderr
    assert sorted(p.name for p in _user_agents(home).iterdir()) == [
        "grant-figure-qa.md",
        "grant-review.md",
    ]


def test_checkout_fallback_when_no_plugin_is_installed(tmp_path: Path):
    empty_home = tmp_path / "empty-home"
    empty_home.mkdir()
    result = _run(empty_home)
    assert result.returncode == 0, result.stderr
    assert sorted(p.name for p in _user_agents(empty_home).iterdir()) == NAMES


def test_errors_are_loud(home: Path, tmp_path: Path):
    bad_scope = _run(home, "--scope", "global")
    assert bad_scope.returncode == 2
    assert "--scope must be user or project" in bad_scope.stderr

    missing = _run(home, "--source", str(tmp_path / "missing"))
    assert missing.returncode == 1
    assert "source directory not found" in missing.stderr

    no_frontmatter = tmp_path / "bad"
    no_frontmatter.mkdir()
    (no_frontmatter / "broken.md").write_text("no frontmatter here\n")
    broken = _run(home, "--source", str(no_frontmatter))
    assert broken.returncode == 1
    assert "has no YAML frontmatter" in broken.stderr
    assert not (_user_agents(home) / "broken.md").exists()

    clash = tmp_path / "clash"
    clash.mkdir()
    (clash / "humanizer.md").write_text(
        "---\nname: humanizer\ndescription: other\n---\nother\n"
    )
    conflict = _run(
        home,
        "--source",
        str(PLUGINS_DIR / "manuscript" / "antigravity" / "agents"),
        "--source",
        str(clash),
    )
    assert conflict.returncode == 1
    assert "two different templates are named humanizer.md" in conflict.stderr
    assert not _user_agents(home).exists()


def test_destination_that_is_not_a_regular_file_is_an_error(home: Path):
    target = _user_agents(home)
    (target / "grant-review.md").mkdir(parents=True)
    for args in ((), ("--force",)):
        result = _run(home, *args)
        assert result.returncode == 1, result.stdout
        assert "grant-review.md exists but is not a regular file" in result.stderr
        assert list((target / "grant-review.md").iterdir()) == []
        assert sorted(p.name for p in target.iterdir()) == ["grant-review.md"]


def test_target_that_is_not_a_directory_is_an_error(home: Path):
    target = _user_agents(home)
    target.write_text("not a directory\n")
    result = _run(home)
    assert result.returncode == 1
    assert "exists but is not a directory" in result.stderr


@pytest.mark.parametrize(
    "header",
    [
        "---\nname: 'paper-review'\ndescription: mine\n---\n",
        "---\r\nname: paper-review\r\ndescription: mine\r\n---\r\n",
        "---\nname: paper-review # mine\ndescription: mine\n---\n",
        '---\nname:   "paper-review"  \ndescription: mine\n---\n',
    ],
    ids=["single-quoted", "crlf", "inline-comment", "double-quoted-padded"],
)
@pytest.mark.parametrize("layout", ["other-file", "directory-form"])
def test_same_name_unmarked_agent_is_a_conflict_even_with_force(
    home: Path, layout: str, header: str
):
    target = _user_agents(home)
    if layout == "other-file":
        existing = target / "my-reviewer.md"
    else:
        existing = target / "paper-review" / "agent.md"
    existing.parent.mkdir(parents=True)
    existing.write_bytes((header + "my own agent\n").encode())
    for args in ((), ("--force",)):
        result = _run(home, *args)
        assert result.returncode == 3, result.stderr
        assert "skipped-conflict paper-review.md" in result.stdout
        assert str(existing) in result.stderr
        assert "skipped-conflict=1" in result.stdout
        assert "removed-stale=0" in result.stdout
        assert not (target / "paper-review.md").exists()
        assert existing.read_bytes().endswith(b"my own agent\n")
    # The conflict does not stop the other agents from installing.
    assert sorted(path.name for path in target.glob("*.md")) == sorted(
        [
            *(name for name in NAMES if name != "paper-review.md"),
            *(["my-reviewer.md"] if layout == "other-file" else []),
        ]
    )
    dry = _run(home, "--dry-run")
    assert dry.returncode == 3, dry.stderr
    assert "skipped-conflict paper-review.md" in dry.stdout


def test_conflict_removes_a_marked_copy_from_an_earlier_run(home: Path):
    target = _user_agents(home)
    assert _run(home).returncode == 0
    owned = target / "paper-review.md"
    assert MARKER in owned.read_text()
    existing = target / "my-reviewer.md"
    existing.write_text(
        "---\nname: paper-review\ndescription: mine\n---\nmy own agent\n"
    )

    dry = _run(home, "--dry-run")
    assert dry.returncode == 3, dry.stderr
    assert "would remove-stale paper-review.md" in dry.stdout
    assert "removed-stale=1" in dry.stdout
    assert owned.exists(), "a dry run must not remove anything"

    result = _run(home)
    assert result.returncode == 3, result.stderr
    assert "skipped-conflict paper-review.md" in result.stdout
    assert "removed-stale    paper-review.md" in result.stdout
    assert "skipped-conflict=1 removed-stale=1" in result.stdout
    assert not owned.exists()
    assert existing.read_text().endswith("my own agent\n")
    assert "unchanged=10" in result.stdout

    # An unmarked file at the destination itself is never removed.
    owned.write_text("---\nname: other\ndescription: mine\n---\nunmarked\n")
    rerun = _run(home)
    assert rerun.returncode == 3, rerun.stderr
    assert "removed-stale=0" in rerun.stdout
    assert owned.read_text().endswith("unmarked\n")


def test_same_name_marked_agent_elsewhere_is_not_a_conflict(home: Path):
    target = _user_agents(home)
    target.mkdir(parents=True)
    (target / "old-copy.md").write_text(
        f"---\nname: paper-review\ndescription: old\n---\n{MARKER}\nold\n"
    )
    result = _run(home)
    assert result.returncode == 0, result.stderr
    assert "installed=11" in result.stdout and "skipped-conflict=0" in result.stdout
