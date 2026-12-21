"""Tests for scripts/update_model_ids.py against a real temporary git repository.

Provider listings are fixture data in the shape the APIs return; nothing in the
updater is replaced. Fixture ids use the made-up ``zeta`` family so that a real
model update, which rewrites ids across ``tests/*.py``, never edits this file.
"""

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location(
    "update_model_ids", ROOT / "scripts" / "update_model_ids.py"
)
assert SPEC and SPEC.loader
updater = importlib.util.module_from_spec(SPEC)
sys.modules["update_model_ids"] = updater
SPEC.loader.exec_module(updater)

ZETA = r"^gpt-(\d+(?:\.\d+)?)-zeta$"
REGISTRY = {
    "providers": {
        "anthropic": {
            "credentials": "ANTHROPIC_API_KEY or federation variables",
            "families": {
                "zeta": {
                    "pattern": r"^claude-zeta-(\d{1,2}(?:-\d{1,2})?)$",
                    "current": "claude-zeta-5-5",
                }
            },
        },
        "openai": {
            "credentials": "OPENAI_API_KEY",
            "families": {"zeta": {"pattern": ZETA, "current": "gpt-6-zeta"}},
        },
    },
    "scan": ["AGENTS.md", "README.md", "plugins/*.md", "plugins/*.json"],
    "retired": ["gpt-1[.]0-zeta"],
}


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    write(tmp_path / "scripts/model_registry.json", json.dumps(REGISTRY, indent=2))
    manifest = '{\n  "name": "demo",\n  "version": "0.1.0"\n}\n'
    for rel in (
        ".claude-plugin/plugin.json",
        ".codex-plugin/plugin.json",
        ".github/plugin/plugin.json",
    ):
        write(tmp_path / "plugins/demo" / rel, manifest)
    write(
        tmp_path / "plugins/demo/skills/s/SKILL.md",
        "Workers run gpt-6-zeta.\nNot gpt-6-zeta-mini, not gpt-6-zeta.1.\n",
    )
    write(tmp_path / "plugins/demo/tests/test_x.py", "# gpt-6-zeta\n")
    write(
        tmp_path / "plugins/other/.claude-plugin/plugin.json",
        '{\n  "name": "other",\n  "version": "1.0.0"\n}\n',
    )
    entries = (
        '[{"name": "demo", "version": "0.1.0"}, {"name": "other", "version": "1.0.0"}]'
    )
    write(
        tmp_path / ".claude-plugin/marketplace.json",
        f'{{\n  "version": "0.9.0",\n  "plugins": {entries}\n}}\n',
    )
    write(
        tmp_path / ".github/plugin/marketplace.json",
        f'{{\n  "metadata": {{"version": "0.9.0"}},\n  "plugins": {entries}\n}}\n',
    )
    write(tmp_path / "CITATION.cff", 'version: 0.9.0\ndate-released: "2026-01-01"\n')
    write(tmp_path / "AGENTS.md", "- **demo** (v0.1.0): uses gpt-6-zeta.\n")
    write(tmp_path / "README.md", "| **demo** | 0.1.0 | x |\n")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    return tmp_path


CREDENTIAL_VARS = (
    "ANTHROPIC_API_KEY",
    "ANTHROPIC_AUTH_TOKEN",
    "ANTHROPIC_FEDERATION_RULE_ID",
    "ANTHROPIC_ORGANIZATION_ID",
    "ANTHROPIC_IDENTITY_TOKEN_FILE",
    "ANTHROPIC_IDENTITY_TOKEN",
    "OPENAI_API_KEY",
    "OPENAI_IDENTITY_PROVIDER_ID",
    "OPENAI_SERVICE_ACCOUNT_ID",
    "OPENAI_IDENTITY_TOKEN_FILE",
    "OPENAI_IDENTITY_TOKEN",
)


@pytest.fixture
def no_keys(monkeypatch):
    for name in CREDENTIAL_VARS:
        monkeypatch.delenv(name, raising=False)


def listing(tmp_path: Path, name: str, payload: object) -> str:
    path = tmp_path / f"{name}.json"
    path.write_text(json.dumps(payload))
    return str(path)


def snapshot(repo: Path) -> dict[Path, str]:
    return {
        p: p.read_text()
        for p in repo.rglob("*")
        if p.is_file() and ".git" not in p.parts
    }


def test_newest_ignores_snapshots_and_variants():
    claude = REGISTRY["providers"]["anthropic"]["families"]["zeta"]["pattern"]
    ids = [
        "claude-zeta-5-5",
        "claude-zeta-6",
        "claude-zeta-5-5-20260101",
        "claude-zeta-6-fast",
    ]
    assert updater.newest(ids, claude) == "claude-zeta-6"
    ids = ["gpt-6-zeta", "gpt-6.10-zeta", "gpt-6.9-zeta", "gpt-7-zeta-mini"]
    assert updater.newest(ids, ZETA) == "gpt-6.10-zeta"
    assert updater.newest(["gpt-6-other"], ZETA) is None


def test_ids_from_listing_reads_api_and_codex_cache_shapes():
    assert updater.ids_from_listing({"data": [{"id": "a"}, {"id": "b"}]}) == ["a", "b"]
    cache = {"models": [{"slug": "gpt-6-zeta"}, {"slug": "x"}]}
    assert updater.ids_from_listing(cache) == ["gpt-6-zeta", "x"]


def test_retired_regex_spares_variants_and_longer_current_ids():
    retired = updater.retired_regex(
        ["gpt\\-6\\-zeta", "claude\\-zeta\\-5", "gpt-1[.]0-zeta"]
    )
    assert retired.search("still uses gpt-6-zeta.")
    assert retired.search("gpt-1.0-zeta")
    assert not retired.search("gpt-6-zeta-mini and gpt-6-zeta.1")
    assert not retired.search("claude-zeta-5-5")


def test_apply_rewrites_exact_ids_and_bumps_versions(
    repo, tmp_path, no_keys, monkeypatch
):
    output = tmp_path / "gh_output"
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    cache = listing(
        tmp_path,
        "codex",
        {"models": [{"slug": "gpt-6-zeta"}, {"slug": "gpt-6.1-zeta"}]},
    )

    assert (
        updater.main(["--apply", "--root", str(repo), "--from-file", f"openai={cache}"])
        == 0
    )

    skill = (repo / "plugins/demo/skills/s/SKILL.md").read_text()
    assert (
        skill == "Workers run gpt-6.1-zeta.\nNot gpt-6-zeta-mini, not gpt-6-zeta.1.\n"
    )
    assert (repo / "plugins/demo/tests/test_x.py").read_text() == "# gpt-6-zeta\n", (
        "outside the scan globs"
    )
    for rel in (
        ".claude-plugin/plugin.json",
        ".codex-plugin/plugin.json",
        ".github/plugin/plugin.json",
    ):
        assert (
            json.loads((repo / "plugins/demo" / rel).read_text())["version"] == "0.1.1"
        )
    assert (
        json.loads((repo / "plugins/other/.claude-plugin/plugin.json").read_text())[
            "version"
        ]
        == "1.0.0"
    )

    claude_mkt = json.loads((repo / ".claude-plugin/marketplace.json").read_text())
    github_mkt = json.loads((repo / ".github/plugin/marketplace.json").read_text())
    assert claude_mkt["version"] == "0.9.1"
    assert github_mkt["metadata"]["version"] == "0.9.1"
    assert [p["version"] for p in claude_mkt["plugins"]] == ["0.1.1", "1.0.0"]
    assert [p["version"] for p in github_mkt["plugins"]] == ["0.1.1", "1.0.0"]
    assert "version: 0.9.1" in (repo / "CITATION.cff").read_text()
    assert (
        repo / "AGENTS.md"
    ).read_text() == "- **demo** (v0.1.1): uses gpt-6.1-zeta.\n"
    assert (repo / "README.md").read_text() == "| **demo** | 0.1.1 | x |\n"

    registry = json.loads((repo / "scripts/model_registry.json").read_text())
    assert (
        registry["providers"]["openai"]["families"]["zeta"]["current"] == "gpt-6.1-zeta"
    )
    assert registry["retired"] == ["gpt-1[.]0-zeta", "gpt\\-6\\-zeta"]
    # anthropic was skipped (no key), so the run is incomplete but not failed
    assert output.read_text() == "changed=true\nincomplete=true\n"


def test_marketplace_version_equal_to_a_plugin_version_still_bumps_once(
    repo, tmp_path, no_keys
):
    for rel in (".claude-plugin/marketplace.json", ".github/plugin/marketplace.json"):
        path = repo / rel
        path.write_text(
            path.read_text().replace('"version": "1.0.0"', '"version": "0.9.0"')
        )
    cache = listing(tmp_path, "codex", {"data": [{"id": "gpt-6.1-zeta"}]})

    assert (
        updater.main(["--apply", "--root", str(repo), "--from-file", f"openai={cache}"])
        == 0
    )

    claude_mkt = json.loads((repo / ".claude-plugin/marketplace.json").read_text())
    assert claude_mkt["version"] == "0.9.1"
    assert [p["version"] for p in claude_mkt["plugins"]] == ["0.1.1", "0.9.0"]


def test_unrecognized_doc_version_format_fails_loudly(repo, tmp_path, no_keys, capsys):
    (repo / "AGENTS.md").write_text("- **demo** version 0.1.0: uses gpt-6-zeta.\n")
    cache = listing(tmp_path, "codex", {"data": [{"id": "gpt-6.1-zeta"}]})

    assert (
        updater.main(["--apply", "--root", str(repo), "--from-file", f"openai={cache}"])
        == 1
    )
    assert (
        "AGENTS.md: lists demo but no version text matches 0.1.0"
        in capsys.readouterr().err
    )


def test_no_newer_id_changes_nothing(repo, tmp_path, no_keys, monkeypatch):
    output = tmp_path / "gh_output"
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    before = snapshot(repo)
    claude = listing(tmp_path, "claude", {"data": [{"id": "claude-zeta-5-5"}]})
    openai = listing(
        tmp_path, "openai", {"data": [{"id": "gpt-6-zeta"}, {"id": "gpt-1.0-zeta"}]}
    )
    args = ["--apply", "--strict", "--root", str(repo)]

    assert (
        updater.main(
            [
                *args,
                "--from-file",
                f"anthropic={claude}",
                "--from-file",
                f"openai={openai}",
            ]
        )
        == 0
    )

    assert {p: p.read_text() for p in before} == before
    assert output.read_text() == "changed=false\nincomplete=false\n"


def test_strict_fails_when_a_provider_is_skipped_or_a_family_unmatched(
    repo, tmp_path, no_keys, capsys
):
    openai = listing(tmp_path, "openai", {"data": [{"id": "gpt-6-zeta"}]})
    assert (
        updater.main(
            ["--strict", "--root", str(repo), "--from-file", f"openai={openai}"]
        )
        == 1
    )
    assert "anthropic: no credential" in capsys.readouterr().err

    claude = listing(tmp_path, "claude", {"data": [{"id": "claude-other-1"}]})
    both = ["--from-file", f"anthropic={claude}", "--from-file", f"openai={openai}"]
    assert updater.main(["--strict", "--root", str(repo), *both]) == 1
    assert "anthropic/zeta: no listed model matches" in capsys.readouterr().err


def test_listed_current_id_missing_is_reported(repo, tmp_path, no_keys, capsys):
    cache = listing(tmp_path, "api", {"data": [{"id": "gpt-1.0-zeta"}]})
    assert updater.main(["--root", str(repo), "--from-file", f"openai={cache}"]) == 0
    assert "`gpt-6-zeta` is no longer listed" in capsys.readouterr().out


def test_no_provider_available_fails(repo, no_keys, capsys):
    assert updater.main(["--root", str(repo)]) == 1
    assert "no provider list available" in capsys.readouterr().err


def test_anthropic_credential_follows_sdk_precedence(tmp_path):
    federation = {
        "ANTHROPIC_FEDERATION_RULE_ID": "fdrl_x",
        "ANTHROPIC_ORGANIZATION_ID": "org",
        "ANTHROPIC_IDENTITY_TOKEN_FILE": str(tmp_path / "missing-jwt"),
    }
    assert updater.anthropic_credential({}) is None
    assert (
        updater.anthropic_credential({"ANTHROPIC_FEDERATION_RULE_ID": "fdrl_x"}) is None
    )
    assert updater.anthropic_credential({**federation, "ANTHROPIC_API_KEY": "k"}) == "k"
    assert (
        updater.anthropic_credential({**federation, "ANTHROPIC_AUTH_TOKEN": "t"}) == "t"
    )
    with pytest.raises(
        updater.UpdateError, match="cannot read ANTHROPIC_IDENTITY_TOKEN_FILE"
    ):
        updater.anthropic_credential(federation)
    (tmp_path / "empty-jwt").write_text("\n")
    with pytest.raises(updater.UpdateError, match="identity token is empty"):
        updater.anthropic_credential(
            {**federation, "ANTHROPIC_IDENTITY_TOKEN_FILE": str(tmp_path / "empty-jwt")}
        )


def test_openai_credential_prefers_key_then_federation(tmp_path):
    federation = {
        "OPENAI_IDENTITY_PROVIDER_ID": "idp_x",
        "OPENAI_SERVICE_ACCOUNT_ID": "sa_x",
        "OPENAI_IDENTITY_TOKEN_FILE": str(tmp_path / "missing-jwt"),
    }
    assert updater.openai_credential({}) is None
    assert updater.openai_credential({"OPENAI_IDENTITY_PROVIDER_ID": "idp_x"}) is None
    assert updater.openai_credential({**federation, "OPENAI_API_KEY": "k"}) == "k"
    with pytest.raises(
        updater.UpdateError, match="cannot read OPENAI_IDENTITY_TOKEN_FILE"
    ):
        updater.openai_credential(federation)


# `agy models` prints a banner, then one tab-separated row per model and effort,
# including rows outside the Gemini families.
AGY_MODELS = (
    "Fetching available models...\n"
    "gemini-4-zeta-high\tGemini 4 Zeta (High)\n"
    "gemini-4-zeta-xhigh\tGemini 4 Zeta (XHigh)\n"
    "gemini-4-zeta-medium\tGemini 4 Zeta (Medium)\n"
    "gemini-pro-orchestrator-zeta\tOrchestrator (Zeta)\n"
    "claude-zeta-5-5-low\tClaude Zeta 5.5 (Low)\n"
)


def with_google(repo: Path) -> None:
    """Add an optional google provider, as the real registry has, to the fixture registry."""
    path = repo / "scripts/model_registry.json"
    registry = json.loads(path.read_text())
    registry["providers"]["google"] = {
        "credentials": "the agy CLI on PATH, signed in",
        "optional": True,
        "families": {
            "zeta": {
                "pattern": r"^gemini-(\d+(?:\.\d+)?)-zeta$",
                "current": "gemini-4-zeta",
            }
        },
    }
    path.write_text(json.dumps(registry, indent=2))


def test_ids_from_listing_reads_agy_text_as_base_ids():
    assert updater.ids_from_listing(AGY_MODELS) == [
        "gemini-4-zeta",
        "gemini-pro-orchestrator-zeta",
        "claude-zeta-5-5",
    ]


def test_google_without_agy_is_a_note_that_does_not_fail_strict(
    repo, tmp_path, no_keys, monkeypatch, capsys
):
    with_google(repo)
    empty = tmp_path / "empty-bin"
    empty.mkdir()
    monkeypatch.setenv("PATH", str(empty))
    output = tmp_path / "gh_output"
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    claude = listing(tmp_path, "claude", {"data": [{"id": "claude-zeta-5-5"}]})
    openai = listing(tmp_path, "openai", {"data": [{"id": "gpt-6-zeta"}]})

    code = updater.main(
        [
            "--strict",
            "--root",
            str(repo),
            "--from-file",
            f"anthropic={claude}",
            "--from-file",
            f"openai={openai}",
        ]
    )

    captured = capsys.readouterr()
    assert code == 0, captured.err
    assert (
        "google: no credential (the agy CLI on PATH, signed in); skipped."
        in captured.out
    )
    assert "google" not in captured.err
    assert output.read_text() == "changed=false\nincomplete=false\n"


def test_google_text_listing_picks_the_newest_base_id(repo, tmp_path, no_keys, capsys):
    with_google(repo)
    saved = tmp_path / "agy-models.txt"
    saved.write_text(AGY_MODELS + "gemini-5-zeta-medium\tGemini 5 Zeta (Medium)\n")

    assert updater.main(["--root", str(repo), "--from-file", f"google={saved}"]) == 0

    assert (
        "| google | zeta | `gemini-4-zeta` | `gemini-5-zeta` |"
        in capsys.readouterr().out
    )


def test_google_unversioned_family_matches_steady_state_and_upgrades(
    repo, tmp_path, no_keys, capsys
):
    pattern = r"^gemini-(?:(\d+(?:\.\d+)?)-)?helium$"
    assert updater.version_of("gemini-helium", pattern) == (0,)
    assert updater.version_of("gemini-5-helium", pattern) == (5,)
    assert updater.newest(["gemini-helium"], pattern) == "gemini-helium"

    with_google(repo)
    path = repo / "scripts/model_registry.json"
    registry = json.loads(path.read_text())
    registry["providers"]["google"]["families"]["helium"] = {
        "pattern": pattern,
        "current": "gemini-helium",
    }
    path.write_text(json.dumps(registry, indent=2))

    claude = listing(tmp_path, "claude", {"data": [{"id": "claude-zeta-5-5"}]})
    openai = listing(tmp_path, "openai", {"data": [{"id": "gpt-6-zeta"}]})

    # Steady state: only the unversioned id is listed; no updates, no unmatched family, no notes.
    steady = tmp_path / "agy-steady.txt"
    steady.write_text(AGY_MODELS + "gemini-helium-medium\tGemini Helium (Medium)\n")
    assert (
        updater.main(
            [
                "--strict",
                "--root",
                str(repo),
                "--from-file",
                f"anthropic={claude}",
                "--from-file",
                f"openai={openai}",
                "--from-file",
                f"google={steady}",
            ]
        )
        == 0
    )
    out = capsys.readouterr().out
    assert "Every family is on its newest listed id." in out
    assert "no longer listed" not in out
    assert "no listed model matches" not in out

    # Upgrade: a versioned release ships alongside the unversioned id.
    upgraded = tmp_path / "agy-upgraded.txt"
    upgraded.write_text(
        AGY_MODELS
        + "gemini-helium-medium\tGemini Helium (Medium)\n"
        + "gemini-5-helium-high\tGemini 5 Helium (High)\n"
    )
    assert (
        updater.main(
            [
                "--strict",
                "--root",
                str(repo),
                "--from-file",
                f"anthropic={claude}",
                "--from-file",
                f"openai={openai}",
                "--from-file",
                f"google={upgraded}",
            ]
        )
        == 0
    )
    out = capsys.readouterr().out
    assert "| google | helium | `gemini-helium` | `gemini-5-helium` |" in out
    assert "no longer listed" not in out
    assert "no listed model matches" not in out


def test_version_of_rejects_pattern_without_capturing_group():
    with pytest.raises(updater.UpdateError, match="capturing group"):
        updater.version_of("gemini-4-helium", r"^gemini-(?:\d+(?:\.\d+)?)-helium$")


def agy_on_path(tmp_path: Path, monkeypatch, body: str) -> None:
    """Prepend a bin dir holding a real `agy` executable that runs ``body`` as sh.

    This stands in for the external Antigravity CLI at its process boundary only;
    the updater's own fetch, parse, and skip logic runs unchanged.
    """
    bin_dir = tmp_path / "agy-bin"
    bin_dir.mkdir()
    agy = bin_dir / "agy"
    agy.write_text(f"#!/bin/sh\n{body}\n")
    agy.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}")


def run_with_google(repo, tmp_path, *extra: str) -> int:
    claude = listing(tmp_path, "claude", {"data": [{"id": "claude-zeta-5-5"}]})
    openai = listing(tmp_path, "openai", {"data": [{"id": "gpt-6-zeta"}]})
    return updater.main(
        [
            *extra,
            "--root",
            str(repo),
            "--from-file",
            f"anthropic={claude}",
            "--from-file",
            f"openai={openai}",
        ]
    )


def test_fetch_google_runs_agy_and_yields_base_ids(
    repo, tmp_path, no_keys, monkeypatch, capsys
):
    with_google(repo)
    rows = AGY_MODELS + "gemini-5-zeta-high\tGemini 5 Zeta (High)\n"
    agy_on_path(tmp_path, monkeypatch, f"printf '%s' '{rows}'")

    assert updater.fetch_google(updater.google_credential(dict(os.environ))) == [
        "gemini-4-zeta",
        "gemini-pro-orchestrator-zeta",
        "claude-zeta-5-5",
        "gemini-5-zeta",
    ]
    assert run_with_google(repo, tmp_path, "--strict") == 0
    out = capsys.readouterr().out
    assert "Checked: anthropic, google, openai." in out
    assert "| google | zeta | `gemini-4-zeta` | `gemini-5-zeta` |" in out


@pytest.mark.parametrize(
    ("body", "reason"),
    [
        ("echo 'not signed in' >&2; exit 1", "`agy models` failed"),
        ("exit 0", "`agy models` listed no models"),
    ],
)
def test_failing_or_empty_agy_skips_google_and_keeps_other_providers(
    repo, tmp_path, no_keys, monkeypatch, capsys, body, reason
):
    with_google(repo)
    agy_on_path(tmp_path, monkeypatch, body)
    output = tmp_path / "gh_output"
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))

    code = run_with_google(repo, tmp_path, "--strict")

    captured = capsys.readouterr()
    assert code == 0, captured.err
    assert "Checked: anthropic, openai." in captured.out
    assert f"- google: {reason}" in captured.out and "Skipped." in captured.out
    assert output.read_text() == "changed=false\nincomplete=false\n"


def test_non_json_listing_fails_for_a_json_provider(repo, tmp_path, no_keys, capsys):
    corrupt = tmp_path / "models_cache.json"
    corrupt.write_text("gpt-7-zeta\tnot json\n")

    assert updater.main(["--root", str(repo), "--from-file", f"openai={corrupt}"]) == 1
    assert f"openai: --from-file {corrupt} is not valid JSON" in capsys.readouterr().err
