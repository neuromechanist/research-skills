"""Docs drift gate: the site must cover every plugin, guide, and nav entry.

Real repository files only (marketplace manifest, mkdocs.yml, docs/). No mocks.
Per-item coverage of the generated reference pages (every skill, agent, command,
and helper script) is checked in tests/test_gen_docs_reference.py.
"""

import json
import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
MARKETPLACE = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())
PLUGINS = [entry["name"] for entry in MARKETPLACE["plugins"]]
NAV = yaml.safe_load((ROOT / "mkdocs.yml").read_text())["nav"]


def _nav_paths(node) -> list[str]:
    """Every page path in a nav subtree, in order."""
    if isinstance(node, str):
        return [node]
    if isinstance(node, list):
        return [path for child in node for path in _nav_paths(child)]
    if isinstance(node, dict):
        return [path for child in node.values() for path in _nav_paths(child)]
    raise AssertionError(f"unexpected nav node: {node!r}")


def _nav_section(title: str) -> list[str]:
    for entry in NAV:
        if isinstance(entry, dict) and title in entry:
            return _nav_paths(entry[title])
    raise AssertionError(f"mkdocs.yml nav has no {title!r} section")


def test_marketplace_lists_plugins():
    assert PLUGINS, ".claude-plugin/marketplace.json lists no plugins"


@pytest.mark.parametrize("plugin", PLUGINS)
def test_every_plugin_has_a_page_and_a_reference_in_the_nav(plugin: str):
    for page, section in (
        (f"plugins/{plugin}.md", "Plugins"),
        (f"reference/{plugin}.md", "Reference"),
    ):
        assert (DOCS / page).is_file(), f"docs/{page} is missing"
        assert page in _nav_section(section), (
            f"mkdocs.yml nav.{section} does not list {page}"
        )


@pytest.mark.parametrize("plugin", PLUGINS)
def test_every_plugin_page_links_to_its_reference(plugin: str):
    text = (DOCS / "plugins" / f"{plugin}.md").read_text()
    assert f"](../reference/{plugin}.md" in text, (
        f"docs/plugins/{plugin}.md does not link to ../reference/{plugin}.md"
    )


@pytest.mark.parametrize("plugin", PLUGINS)
def test_home_page_plugin_table_lists_every_plugin(plugin: str):
    rows = re.findall(
        r"^\| \[[^\]]+\]\(plugins/([a-z0-9-]+)\.md\) \|",
        (DOCS / "index.md").read_text(),
        re.MULTILINE,
    )
    assert plugin in rows, f"docs/index.md plugin table has no row for {plugin}"


def test_no_plugin_page_without_a_marketplace_entry():
    pages = {p.stem for p in (DOCS / "plugins").glob("*.md")}
    references = {p.stem for p in (DOCS / "reference").glob("*.md")} - {"index"}
    assert pages == set(PLUGINS), (
        f"docs/plugins/ pages differ from the marketplace: {sorted(pages ^ set(PLUGINS))}"
    )
    assert references == set(PLUGINS), (
        f"docs/reference/ pages differ from the marketplace: {sorted(references ^ set(PLUGINS))}"
    )


def test_every_guide_is_in_the_nav():
    guides = sorted(f"guides/{p.name}" for p in (DOCS / "guides").glob("*.md"))
    assert guides, "docs/guides/ has no pages"
    listed = _nav_section("Guides")
    missing = [g for g in guides if g not in listed]
    assert not missing, f"mkdocs.yml nav.Guides does not list {missing}"


def test_every_nav_entry_exists():
    paths = [p for p in _nav_paths(NAV) if "://" not in p]
    missing = [p for p in paths if not (DOCS / p).is_file()]
    assert not missing, f"mkdocs.yml nav lists missing pages: {missing}"
    duplicates = sorted({p for p in paths if paths.count(p) > 1})
    assert not duplicates, f"mkdocs.yml nav lists pages more than once: {duplicates}"


def test_docs_workflow_checks_the_reference_before_building():
    steps = yaml.safe_load((ROOT / ".github" / "workflows" / "docs.yml").read_text())[
        "jobs"
    ]["build"]["steps"]
    runs = [step.get("run", "") for step in steps]
    check = next(
        (i for i, run in enumerate(runs) if "gen_docs_reference.py --check" in run),
        None,
    )
    build = next(
        (i for i, run in enumerate(runs) if "mkdocs build --strict" in run), None
    )
    assert check is not None, "docs.yml does not run gen_docs_reference.py --check"
    assert build is not None, "docs.yml does not run mkdocs build --strict"
    assert check < build, "docs.yml must check the reference before building the site"
