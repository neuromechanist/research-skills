"""Real-process contract tests for the project preflight entrypoint."""

import json
import os
import shutil
import subprocess
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PREFLIGHT = ROOT / "plugins" / "project" / "scripts" / "project-preflight"


def _repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "--quiet", str(repo)], check=True)
    return repo


# Variables the preflight script reads to describe the host agent and its
# credentials. A developer's own session sets them, so inheriting them makes
# expectations such as "effort is unknown" depend on where pytest runs.
AMBIENT_AGENT_ENV = (
    "CODEX_MODEL",
    "CLAUDE_MODEL",
    "COPILOT_MODEL",
    "CODEX_REASONING_EFFORT",
    "CLAUDE_EFFORT",
    "COPILOT_EFFORT",
    "CODEX_NATIVE_SUBAGENTS",
    "CLAUDE_NATIVE_AGENTS",
    "COPILOT_NATIVE_AGENTS",
    "GH_TOKEN",
    "GITHUB_TOKEN",
)


def _run(repo: Path, **overrides: str) -> subprocess.CompletedProcess[str]:
    env = {k: v for k, v in os.environ.items() if k not in AMBIENT_AGENT_ENV}
    env.update(
        {
            "PROJECT_PREFLIGHT_NETWORK_PROBE_COMMAND": "true",
            "PROJECT_PREFLIGHT_AGENT_STATUS": "unavailable",
            "PROJECT_PREFLIGHT_GH_BIN": "/private/tmp/project-preflight-missing-gh",
            **overrides,
        }
    )
    return subprocess.run(
        [str(PREFLIGHT), "--format", "json"],
        cwd=repo,
        env=env,
        check=False,
        capture_output=True,
        text=True,
    )


def _data(result: subprocess.CompletedProcess[str]) -> dict:
    assert result.returncode == 0, result.stderr
    assert not result.stderr
    return json.loads(result.stdout)


def test_healthy_repository_state_is_machine_readable(tmp_path: Path):
    data = _data(_run(_repo(tmp_path)))

    assert data["current_branch"] in {"master", "main", "detached"}
    assert data["worktree_count"] == 1
    assert data["gh_network_status"] == "reachable"
    assert data["native_agent_status"] == "unavailable"
    assert data["dirty_paths"] == []


def test_missing_gh_is_optional_and_not_reported_as_auth_failure(tmp_path: Path):
    data = _data(_run(_repo(tmp_path)))

    assert data["gh_command_status"] == "unavailable"
    assert data["gh_auth_status"] == "unavailable"
    assert "not authenticated" not in data["gh_error"]


@pytest.mark.skipif(shutil.which("gh") is None, reason="GitHub CLI is not installed")
def test_invalid_auth_is_distinguished_from_missing_command(tmp_path: Path):
    config_dir = tmp_path / "empty-gh-config"
    config_dir.mkdir()
    data = _data(
        _run(
            _repo(tmp_path),
            PROJECT_PREFLIGHT_GH_BIN=shutil.which("gh") or "gh",
            GH_CONFIG_DIR=str(config_dir),
        )
    )

    assert data["gh_command_status"] == "available"
    assert data["gh_auth_status"] == "not_authenticated"
    assert data["gh_token_status"] == "missing_or_invalid"


@pytest.mark.skipif(shutil.which("gh") is None, reason="GitHub CLI is not installed")
def test_network_failure_does_not_collapse_into_unauthenticated(tmp_path: Path):
    data = _data(
        _run(
            _repo(tmp_path),
            PROJECT_PREFLIGHT_NETWORK_PROBE_COMMAND="false",
            PROJECT_PREFLIGHT_GH_BIN=shutil.which("gh") or "gh",
        )
    )

    assert data["gh_network_status"] == "unreachable"
    assert data["gh_auth_status"] == "unknown_network_unavailable"
    assert "network" in data["gh_error"].lower()


def test_child_shell_credential_mismatch_is_visible_without_exposing_token(
    tmp_path: Path,
):
    result = _run(
        _repo(tmp_path),
        GH_TOKEN="parent-token",
        PROJECT_PREFLIGHT_CHILD_GH_TOKEN_PRESENT="false",
    )
    data = _data(result)

    assert data["gh_child_credential_status"] == "mismatch"
    assert "parent-token" not in result.stdout


def test_no_native_agent_is_successful_and_actionable(tmp_path: Path):
    data = _data(_run(_repo(tmp_path), PROJECT_PREFLIGHT_AGENT_STATUS="unavailable"))

    assert data["native_agent_status"] == "unavailable"
    assert data["agent_model"] == "unknown"
    assert data["agent_effort"] == "unknown"


def _fake_agy(directory: Path, version_line: str = "1.5.27") -> Path:
    """An executable `agy` on PATH; only the external CLI boundary is replaced."""
    directory.mkdir(parents=True, exist_ok=True)
    agy = directory / "agy"
    agy.write_text(f'#!/bin/sh\n[ "$1" = "--version" ] && echo "{version_line}"\n')
    agy.chmod(0o755)
    return directory


def test_missing_agy_reports_false_and_no_warning(tmp_path: Path):
    data = _data(_run(_repo(tmp_path), PATH="/usr/bin:/bin"))

    assert data["has_agy"] is False
    assert data["agy_version"] == "unknown"
    assert data["agy_git_warning"] == ""


def test_agy_version_reported_in_json_and_text(tmp_path: Path):
    repo = _repo(tmp_path)
    bin_dir = _fake_agy(tmp_path / "bin", "9.8.7")
    path = f"{bin_dir}:/usr/bin:/bin"

    data = _data(_run(repo, PATH=path, PROJECT_PREFLIGHT_OS="Linux"))
    env = {k: v for k, v in os.environ.items() if k not in AMBIENT_AGENT_ENV}
    env.update(
        PATH=path,
        PROJECT_PREFLIGHT_OS="Linux",
        PROJECT_PREFLIGHT_NETWORK_PROBE_COMMAND="true",
        PROJECT_PREFLIGHT_GH_BIN="/private/tmp/project-preflight-missing-gh",
    )
    text = subprocess.run(
        [str(PREFLIGHT)], cwd=repo, env=env, check=True, capture_output=True, text=True
    ).stdout

    assert data["has_agy"] is True
    assert data["agy_version"] == "9.8.7"
    assert data["agy_git_warning"] == ""
    assert "HAS_AGY=true" in text
    assert "AGY_VERSION=9.8.7" in text
    assert "AGY_GIT_WARNING=" not in text


@pytest.mark.skipif(not Path("/usr/bin/git").exists(), reason="no /usr/bin/git")
def test_macos_git_shim_first_on_path_warns_under_agy(tmp_path: Path):
    bin_dir = _fake_agy(tmp_path / "bin")
    data = _data(
        _run(
            _repo(tmp_path),
            PATH=f"{bin_dir}:/usr/bin:/bin",
            PROJECT_PREFLIGHT_OS="Darwin",
        )
    )

    warning = data["agy_git_warning"]
    assert "/usr/bin/git" in warning
    assert "xcode-select: unable to read data link" in warning
    assert "/Library/Developer/CommandLineTools/usr/bin" in warning


@pytest.mark.skipif(not Path("/usr/bin/git").exists(), reason="no /usr/bin/git")
def test_git_ahead_of_shim_clears_the_warning(tmp_path: Path):
    bin_dir = _fake_agy(tmp_path / "bin")
    (bin_dir / "git").symlink_to("/usr/bin/git")
    data = _data(
        _run(
            _repo(tmp_path),
            PATH=f"{bin_dir}:/usr/bin:/bin",
            PROJECT_PREFLIGHT_OS="Darwin",
        )
    )

    assert data["has_agy"] is True
    assert data["agy_git_warning"] == ""


@pytest.mark.skipif(shutil.which("pgrep") is None, reason="pgrep is not installed")
def test_hung_agy_version_is_bounded_and_unknown(tmp_path: Path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    agy = bin_dir / "agy"
    agy.write_text("#!/bin/sh\nsleep 31.7\necho 1.0.0\n")
    agy.chmod(0o755)
    tmp_dir = tmp_path / "tmpdir"
    tmp_dir.mkdir()

    started = time.monotonic()
    data = _data(
        _run(
            _repo(tmp_path),
            PATH=f"{bin_dir}:/usr/bin:/bin",
            PROJECT_PREFLIGHT_OS="Linux",
            TMPDIR=str(tmp_dir),
        )
    )
    elapsed = time.monotonic() - started

    assert data["has_agy"] is True
    assert data["agy_version"] == "unknown"
    assert elapsed < 10
    assert list(tmp_dir.glob("project-preflight-agy.*")) == []
    for pattern in (f"{bin_dir}/agy", "sleep 31.7"):
        for _ in range(20):
            alive = subprocess.run(
                ["pgrep", "-f", pattern], capture_output=True, text=True, check=False
            ).stdout.strip()
            if not alive:
                break
            time.sleep(0.05)
        assert alive == "", f"left running: {pattern}"
