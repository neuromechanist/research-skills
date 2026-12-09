"""Antigravity (agy) downstream surfaces: update-rules checks and the hook template."""

import json
import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "plugins" / "project"
DIFF = PROJECT / "scripts" / "project-diff-rules"
TEMPLATES = PROJECT / "templates" / "agents"
HOOKS_JSON = TEMPLATES / "hooks.json"
HOOK_SCRIPT = TEMPLATES / "hooks" / "deny-package-managers.sh"


def _run_diff(project: Path) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PATH"] = os.pathsep.join(("/usr/bin", "/bin"))
    return subprocess.run(
        [str(DIFF), "project", str(project)],
        cwd=project,
        env=env,
        check=False,
        capture_output=True,
        text=True,
    )


def _skill(directory: Path) -> None:
    directory.mkdir(parents=True)
    (directory / "SKILL.md").write_text("---\nname: x\ndescription: x\n---\n")


def test_diff_reports_claude_skill_dirs_agy_does_not_scan(tmp_path: Path):
    _skill(tmp_path / ".claude" / "skills" / "local")
    _skill(tmp_path / ".claude" / "plugins" / "nemar" / "skills" / "upload")
    (tmp_path / ".claude" / "plugins" / "empty" / "skills").mkdir(parents=True)

    result = _run_diff(tmp_path)

    assert result.returncode == 0, result.stderr
    assert "HAS_AGY_SKILLS_JSON=false" in result.stdout
    assert "AGY_SKILLS_UNLISTED=.claude/skills" in result.stdout
    assert "AGY_SKILLS_UNLISTED=.claude/plugins/nemar/skills" in result.stdout
    assert ".claude/plugins/empty/skills" not in result.stdout
    assert not (tmp_path / ".agents").exists()


@pytest.mark.parametrize(
    "listed",
    [".claude/plugins/nemar/skills", "./.claude/plugins/nemar/skills/"],
)
def test_diff_reads_existing_skills_json_entries(tmp_path: Path, listed: str):
    _skill(tmp_path / ".claude" / "plugins" / "nemar" / "skills" / "upload")
    _skill(tmp_path / ".claude" / "skills" / "local")
    skills_json = tmp_path / ".agents" / "skills.json"
    skills_json.parent.mkdir()
    original = json.dumps({"entries": [{"path": listed}]}, indent=2)
    skills_json.write_text(original)

    result = _run_diff(tmp_path)

    assert result.returncode == 0, result.stderr
    assert "HAS_AGY_SKILLS_JSON=true" in result.stdout
    assert "AGY_SKILLS_LISTED=.claude/plugins/nemar/skills" in result.stdout
    assert "AGY_SKILLS_UNLISTED=.claude/skills" in result.stdout
    assert skills_json.read_text() == original


def test_diff_dot_in_plugin_name_is_matched_literally(tmp_path: Path):
    _skill(tmp_path / ".claude" / "plugins" / "my.plug" / "skills" / "a")
    skills_json = tmp_path / ".agents" / "skills.json"
    skills_json.parent.mkdir()
    skills_json.write_text('{"entries": [{"path": ".claude/plugins/myXplug/skills"}]}')

    result = _run_diff(tmp_path)

    assert "AGY_SKILLS_UNLISTED=.claude/plugins/my.plug/skills" in result.stdout


def test_diff_reports_plugin_slash_commands_in_agents_md(tmp_path: Path):
    (tmp_path / "AGENTS.md").write_text(
        "# Project\n"
        "## Workflow\n"
        "Run `/project:epic-dev` for epics (or /project:epic-status).\n"
        "Docs at https://example.org/a:b and paths like src/mod:fn stay.\n"
        "Use the `project:epic-dev` skill.\n"
    )

    result = _run_diff(tmp_path)

    assert result.returncode == 0, result.stderr
    hits = [
        line
        for line in result.stdout.splitlines()
        if line.startswith("AGENTS_SLASH_COMMAND=")
    ]
    assert hits == [
        "AGENTS_SLASH_COMMAND=3:/project:epic-dev",
        "AGENTS_SLASH_COMMAND=3:/project:epic-status",
    ]
    assert "HAS_AGY_HOOKS=false" in result.stdout
    assert result.stdout.rstrip().endswith("STATUS=complete")


def test_diff_reports_existing_agy_hooks(tmp_path: Path):
    hooks = tmp_path / ".agents" / "hooks.json"
    hooks.parent.mkdir()
    hooks.write_text("{}\n")

    result = _run_diff(tmp_path)

    assert "HAS_AGY_HOOKS=true" in result.stdout


def test_template_agents_md_names_skills_portably(tmp_path: Path):
    text = (TEMPLATES / "AGENTS.md").read_text()
    (tmp_path / "AGENTS.md").write_text(text)

    result = _run_diff(tmp_path)

    assert "the `project:epic-dev` skill" in text
    assert result.returncode == 0, result.stderr
    assert "AGENTS_SLASH_COMMAND=" not in result.stdout


def test_hooks_template_matches_agy_hooks_schema():
    hooks = json.loads(HOOKS_JSON.read_text())

    assert list(hooks) == ["deny-package-managers"]
    spec = hooks["deny-package-managers"]
    assert set(spec) == {"PreToolUse"}
    (group,) = spec["PreToolUse"]
    assert group["matcher"] == "run_command"
    (handler,) = group["hooks"]
    assert handler["type"] == "command"
    assert handler["command"] == "sh ./hooks/deny-package-managers.sh"
    assert isinstance(handler["timeout"], int)


def _decide(command_line: str) -> subprocess.CompletedProcess[str]:
    payload = {
        "toolCall": {
            "id": "toolu_01",
            "name": "run_command",
            "args": {"CommandLine": command_line, "WaitMsBeforeAsync": 5000},
        },
        "stepIdx": 3,
        "hookEventName": "PreToolUse",
        "cwd": "/workspace/project",
    }
    return subprocess.run(
        ["sh", str(HOOK_SCRIPT)],
        input=json.dumps(payload, indent=2),
        check=False,
        capture_output=True,
        text=True,
    )


@pytest.mark.parametrize(
    "command_line",
    [
        "npm --version",
        "npx tsc --noEmit",
        "cd web && npm install",
        "ls; pip list",
        "pip install requests",
        "sudo pip3 install x",
        "python3 -m pip install x",
        "/usr/local/bin/npm ci",
        "CI=1 npx vitest",
    ],
)
def test_hook_denies_package_managers(command_line: str):
    result = _decide(command_line)

    assert result.returncode == 0
    decision = json.loads(result.stdout)
    assert decision["decision"] == "deny"
    assert "bun" in decision["reason"] and "uv" in decision["reason"]


@pytest.mark.parametrize(
    "command_line",
    [
        "uv pip install x",
        "uv run pytest",
        "bun add zod",
        "bunx tsc",
        "echo npm",
        'git commit -m "bump npm docs"',
        "pipx --version",
    ],
)
def test_hook_allows_other_commands(command_line: str):
    result = _decide(command_line)

    assert result.returncode == 0
    assert json.loads(result.stdout) == {"decision": "allow"}


def test_hook_allows_payload_without_command_line():
    result = subprocess.run(
        ["sh", str(HOOK_SCRIPT)],
        input='{"toolCall": {"name": "read_file", "args": {"Path": "/x"}}}',
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    assert json.loads(result.stdout) == {"decision": "allow"}
