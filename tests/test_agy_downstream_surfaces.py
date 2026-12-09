"""Antigravity (agy) downstream surfaces: update-rules checks and the hook template."""

import json
import os
import subprocess
import time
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


def test_diff_slash_scan_skips_mount_modes_and_catches_markup(tmp_path: Path):
    (tmp_path / "AGENTS.md").write_text(
        "# Project\n"
        "Mount with -v $PWD/data:/data:ro and -v /tmp:/tmp:rw or /cache:cached.\n"
        "Run */project:epic-dev* or <code>/project:release-prep</code> or _/project:x_.\n"
        "Paths a_/b:c and foo_bar/baz:qux stay unreported.\n"
    )

    result = _run_diff(tmp_path)

    hits = [
        line
        for line in result.stdout.splitlines()
        if line.startswith("AGENTS_SLASH_COMMAND=")
    ]
    assert hits == [
        "AGENTS_SLASH_COMMAND=3:/project:epic-dev",
        "AGENTS_SLASH_COMMAND=3:/project:release-prep",
        "AGENTS_SLASH_COMMAND=3:/project:x",
    ]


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


def _agy_encode(payload: dict) -> str:
    """Encode a payload the way agy 1.5.27 sends it (probe in the research note).

    Compact JSON on one line, with Go's HTML escaping of &, <, and >.
    """
    text = json.dumps(payload, separators=(",", ":"))
    return text.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")


def _decide(command_line: str) -> subprocess.CompletedProcess[str]:
    payload = {
        "conversationId": "c0",
        "hookEventName": "PreToolUse",
        "lastUserInput": "please do not run npm",
        "stepIdx": 3,
        "toolCall": {
            "args": {
                "CommandLine": command_line,
                "WaitMsBeforeAsync": 5000,
                "toolSummary": "x",
            },
            "id": "toolu_01",
            "name": "run_command",
        },
    }
    return subprocess.run(
        ["sh", str(HOOK_SCRIPT)],
        input=_agy_encode(payload),
        check=False,
        capture_output=True,
        text=True,
    )


def test_agy_encoding_matches_the_probe():
    encoded = _agy_encode({"CommandLine": "cd . && echo hi\necho two"})

    assert encoded == '{"CommandLine":"cd . \\u0026\\u0026 echo hi\\necho two"}'


@pytest.mark.parametrize(
    "command_line",
    [
        "npm --version",
        "npx tsc --noEmit",
        "cd web && npm install",
        "cd web&&npm ci",
        "echo hi\nnpm install",
        "echo hi\r\nnpx x",
        "echo hi\tnpm i",
        "ls; pip list",
        "ls | xargs npm install",
        "true || npm i",
        "(npm i)",
        "echo $(npm bin)",
        "pip install requests",
        "pip3.12 install x",
        "sudo pip3 install x",
        "sudo -H pip install x",
        "python3 -m pip install x",
        "python3.12 -m pip install x",
        "uv pip install x",
        "/usr/local/bin/npm ci",
        "CI=1 npx vitest",
        "env npm i",
        "env -i FOO=1 npm i",
        "command npm i",
        "exec npm start",
        "time npm test",
        "nohup npm start",
        "nice -n 5 pip install x",
        'bash -c "npm install"',
        "sh -c 'cd web && npm ci'",
        'zsh -lc "pip install x"',
        "npm install > log.txt 2>&1",
        "if true; then npm i; fi",
        "for p in a b; do pip install $p; done",
        "if ! npm test; then echo failed; fi",
        "while true; do npx x; done",
        "command -p npm i",
        "cat <<EOF\nhello\nEOF\nnpm i",
        "cat <<-'EOF'\n\tnpm i\n\tEOF\nnpm ci",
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
        "uv run pytest",
        "uv add requests",
        "uv pip list",
        "bun add zod",
        "bunx tsc",
        "echo npm",
        "echo npm is banned",
        "grep pip README.md",
        "ls node_modules",
        "rg -n 'npm install' docs",
        'git commit -m "bump npm docs"',
        'git commit -m "use bun; npm is banned"',
        "pipx --version",
        "cat package.json && bun test",
        "python3 -m pytest",
        'bash -c "echo npm"',
        "command -v npm",
        "command -V pip3",
        "if command -v npm; then echo found; fi",
        "cat > notes.md <<EOF\nnpm i\npip install x\nEOF\necho done",
        "cat <<'END'\nnpx tsc\nEND",
        "cat <<< 'npm i'",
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


def _timed(command_line: str) -> tuple[dict, float]:
    started = time.monotonic()
    result = _decide(command_line)
    elapsed = time.monotonic() - started
    assert result.returncode == 0
    return json.loads(result.stdout), elapsed


BIG_BODY = ("x" * 99 + "\n") * 2000  # 200 KB


def test_hook_large_heredoc_then_npm_is_denied_fast():
    decision, elapsed = _timed(f"cat > big.txt <<EOF\n{BIG_BODY}EOF\necho done; npm i")

    assert decision["decision"] == "deny"
    assert elapsed < 2


def test_hook_large_heredoc_body_with_npm_is_allowed_fast():
    decision, elapsed = _timed(
        f"cat > big.txt <<'EOF'\n{BIG_BODY}npm i\nEOF\necho done"
    )

    assert decision == {"decision": "allow"}
    assert elapsed < 2


def test_hook_many_quoted_arguments_stay_fast():
    decision, elapsed = _timed(" ".join(['echo "a b; c"'] * 3000) + "; npm i")

    assert decision["decision"] == "deny"
    assert elapsed < 2
