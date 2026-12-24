"""The hed-engine plugin declares one language server for two hosts.

Claude Code and Copilot CLI name the file-extension map differently
(``extensionToLanguage`` and ``fileExtensions``), so each manifest carries its own
declaration. These checks read the real manifests and fail when the two drift apart.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "hed-engine"


def _load(path: Path) -> dict:
    return json.loads(path.read_text())


CLAUDE = _load(PLUGIN / ".claude-plugin" / "plugin.json")
COPILOT = _load(PLUGIN / ".github" / "plugin" / "plugin.json")


def _entry(marketplace: str) -> dict | None:
    plugins = _load(ROOT / marketplace)["plugins"]
    return next((p for p in plugins if p["name"] == "hed-engine"), None)


def test_both_hosts_declare_the_same_servers():
    assert CLAUDE["lspServers"], "the Claude manifest declares no language server"
    assert CLAUDE["lspServers"].keys() == COPILOT["lspServers"].keys()


def test_both_hosts_run_the_same_command():
    for name, claude in CLAUDE["lspServers"].items():
        copilot = COPILOT["lspServers"][name]
        assert (claude["command"], claude["args"]) == (
            copilot["command"],
            copilot["args"],
        ), f"server {name!r}: the Claude and Copilot commands differ"


def test_both_hosts_map_the_same_file_extensions():
    for name, claude in CLAUDE["lspServers"].items():
        assert claude["extensionToLanguage"], f"server {name!r} handles no files"
        assert (
            claude["extensionToLanguage"]
            == COPILOT["lspServers"][name]["fileExtensions"]
        ), f"server {name!r}: the Claude and Copilot file extensions differ"


def test_claude_code_installs_the_plugin_disabled():
    """The server handles every .json file, so a user turns it on by choice."""
    assert CLAUDE["defaultEnabled"] is False
    # A marketplace entry's defaultEnabled overrides the manifest's.
    entry = _entry(".claude-plugin/marketplace.json")
    assert entry is not None
    assert entry.get("defaultEnabled", False) is False


def test_codex_does_not_list_the_plugin():
    """Codex plugins have no language server support, so the plugin would do nothing."""
    assert _entry(".agents/plugins/marketplace.json") is None
    assert not (PLUGIN / ".codex-plugin").exists()
