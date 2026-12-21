"""Marketplace integrity checks.

Real filesystem and JSON assertions only (no mocks, no LLM calls). These guard the
class of regressions that are easy to introduce by hand across many manifests and
skill/agent files:

- every plugin/marketplace manifest is valid JSON;
- each plugin's version is identical everywhere it is declared (plugin.json for both
  ecosystems plus native Copilot manifests and the marketplace manifests);
- the marketplace top-level version matches across manifests;
- every review/QA agent shell points its ``test -f "$REF/<procedure>.md"`` guard at a
  procedure file that actually exists in the matching skill's ``references/``;
- review/QA agent descriptions stay scoped to "invoked by the <skill> skill".

Run: ``uv run --with pytest pytest tests/ -q``
"""

import importlib.util
import json
import os
import re
import shutil
import stat
import subprocess
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PLUGINS_DIR = ROOT / "plugins"
PLUGINS = sorted(
    p.name for p in PLUGINS_DIR.iterdir() if (p / ".claude-plugin" / "plugin.json").exists()
)
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
FRONTMATTER = re.compile(r"\A---\n(?P<body>.*?)\n---", re.DOTALL)
MAX_SKILL_DESCRIPTION_CHARS = 1024


def _load(path: Path):
    return json.loads(path.read_text())


def _marketplace_entry(manifest: dict, name: str):
    return next((p for p in manifest.get("plugins", []) if p.get("name") == name), None)


def _frontmatter_lines(path: Path) -> list[str]:
    text = path.read_text()
    match = FRONTMATTER.match(text)
    assert match, f"{path.relative_to(ROOT)}: missing YAML frontmatter"
    return match.group("body").splitlines()


def _single_line_frontmatter_value(path: Path, key: str) -> str:
    prefix = f"{key}:"
    for line in _frontmatter_lines(path):
        if line.startswith(prefix):
            return line[len(prefix) :].strip()
    raise AssertionError(f"{path.relative_to(ROOT)}: missing {key!r} in frontmatter")


def _decode_frontmatter_string(path: Path, key: str) -> str:
    raw = _single_line_frontmatter_value(path, key)
    if (raw.startswith("'") and raw.endswith("'")) or (
        raw.startswith('"') and raw.endswith('"')
    ):
        return raw[1:-1]
    assert ": " not in raw, (
        f"{path.relative_to(ROOT)}: unquoted {key!r} contains ': ', which Codex rejects"
    )
    return raw


def test_all_manifests_are_valid_json():
    manifests = (
        list(PLUGINS_DIR.glob("*/.claude-plugin/plugin.json"))
        + list(PLUGINS_DIR.glob("*/.codex-plugin/plugin.json"))
        + list(PLUGINS_DIR.glob("*/.github/plugin/plugin.json"))
        + [
            ROOT / ".claude-plugin/marketplace.json",
            ROOT / ".github/plugin/marketplace.json",
            ROOT / ".agents/plugins/marketplace.json",
        ]
    )
    for m in manifests:
        assert m.exists(), f"missing manifest: {m.relative_to(ROOT)}"
        _load(m)  # raises JSONDecodeError on malformed JSON


def test_skill_frontmatter_is_codex_loadable():
    skills = sorted(PLUGINS_DIR.glob("*/skills/*/SKILL.md"))
    assert skills, "no plugin skills found"

    for skill in skills:
        description = _decode_frontmatter_string(skill, "description")
        assert description, f"{skill.relative_to(ROOT)}: empty description"
        assert len(description) <= MAX_SKILL_DESCRIPTION_CHARS, (
            f"{skill.relative_to(ROOT)}: description is {len(description)} characters; "
            f"Codex maximum is {MAX_SKILL_DESCRIPTION_CHARS}"
        )


@pytest.mark.parametrize("plugin", PLUGINS)
def test_plugin_version_consistent_across_manifests(plugin):
    canonical = _load(PLUGINS_DIR / plugin / ".claude-plugin/plugin.json")["version"]
    assert SEMVER.match(canonical), f"{plugin}: version is not semver: {canonical!r}"

    codex = PLUGINS_DIR / plugin / ".codex-plugin/plugin.json"
    if codex.exists():
        assert _load(codex)["version"] == canonical, (
            f"{plugin}: .codex-plugin version != .claude-plugin"
        )

    copilot = PLUGINS_DIR / plugin / ".github/plugin/plugin.json"
    assert copilot.exists(), f"{plugin}: missing native Copilot manifest"
    assert _load(copilot)["version"] == canonical, (
        f"{plugin}: .github/plugin version != .claude-plugin"
    )

    claude_mkt = _marketplace_entry(_load(ROOT / ".claude-plugin/marketplace.json"), plugin)
    assert claude_mkt is not None, f"{plugin}: absent from .claude-plugin/marketplace.json"
    assert claude_mkt["version"] == canonical, (
        f"{plugin}: .claude-plugin/marketplace.json {claude_mkt['version']} != plugin.json {canonical}"
    )

    gh_mkt = _marketplace_entry(_load(ROOT / ".github/plugin/marketplace.json"), plugin)
    assert gh_mkt is not None, f"{plugin}: absent from .github/plugin/marketplace.json"
    assert gh_mkt["version"] == canonical, (
        f"{plugin}: .github/plugin/marketplace.json {gh_mkt['version']} != plugin.json {canonical}"
    )


def test_marketplace_toplevel_version_matches():
    claude_top = _load(ROOT / ".claude-plugin/marketplace.json")["version"]
    gh_top = _load(ROOT / ".github/plugin/marketplace.json")["metadata"]["version"]
    assert SEMVER.match(claude_top), f"marketplace version not semver: {claude_top!r}"
    assert claude_top == gh_top, (
        f"marketplace top-level version mismatch: claude {claude_top} != github {gh_top}"
    )


def test_citation_version_matches_marketplace():
    """The release workflow tags the marketplace version, and Zenodo archives that release."""
    top = _load(ROOT / ".claude-plugin/marketplace.json")["version"]
    match = re.search(r"^version:\s*(\S+)\s*$", (ROOT / "CITATION.cff").read_text(), re.MULTILINE)
    assert match, "CITATION.cff: missing version"
    assert match.group(1) == top, (
        f"CITATION.cff version {match.group(1)} != marketplace version {top}"
    )


def test_same_name_command_and_skill_do_not_double_list_in_claude_code():
    """Claude Code lists a command and a skill with the same name as two menu rows.

    The command wins at run time, so the skill (the Codex and Copilot entrypoint)
    must be hidden from the Claude Code menu with `user-invocable: false`.
    """
    collisions = []
    for commands_dir in sorted(PLUGINS_DIR.glob("*/commands")):
        for command in sorted(commands_dir.glob("*.md")):
            skill = commands_dir.parent / "skills" / command.stem / "SKILL.md"
            if skill.exists():
                collisions.append(skill)
    assert collisions, "expected at least one command/skill name collision to guard"
    for skill in collisions:
        assert "user-invocable: false" in _frontmatter_lines(skill), (
            f"{skill.relative_to(ROOT)} shares a name with a command; "
            "add `user-invocable: false` to its frontmatter"
        )


def test_project_model_routing_contract_is_cross_agent():
    router = (PLUGINS_DIR / "project" / "skills" / "model-router" / "SKILL.md").read_text()
    fanout = (PLUGINS_DIR / "project" / "skills" / "agent-fanout" / "SKILL.md").read_text()
    for doc_name, text in (("model-router", router), ("agent-fanout", fanout)):
        for model in ("Fable", "Opus", "Astra", "Sol", "Terra", "Luna", "Neon", "Carbon", "Helium"):
            assert model in text, f"{doc_name} routing is missing {model}"

    consumers = [
        PLUGINS_DIR / "project" / "skills" / "agent-fanout" / "SKILL.md",
        PLUGINS_DIR / "project" / "skills" / "manager-loop" / "SKILL.md",
        PLUGINS_DIR / "project" / "skills" / "implementation-planning" / "SKILL.md",
        PLUGINS_DIR / "project" / "skills" / "epic-dev" / "SKILL.md",
        PLUGINS_DIR / "project" / "skills" / "workflow-reference" / "SKILL.md",
    ]
    for path in consumers:
        assert "model-router" in path.read_text(), (
            f"{path.relative_to(ROOT)} does not reference central model-router policy"
        )


def test_codex_model_ids_are_current_and_frontier_tier_is_opt_in():
    fanout = (PLUGINS_DIR / "project" / "skills" / "agent-fanout" / "SKILL.md").read_text()
    # Current and retired ids come from the registry that scripts/update_model_ids.py maintains.
    registry = json.loads((ROOT / "scripts" / "model_registry.json").read_text())
    for family in registry["providers"]["openai"]["families"].values():
        model_id = family["current"]
        assert model_id in fanout, f"agent-fanout routing table is missing {model_id}"
    assert "opt-in" in fanout

    # Sonnet is retired from Claude routing: Opus `medium` replaces Sonnet `xhigh`.
    spec = importlib.util.spec_from_file_location("update_model_ids", ROOT / "scripts" / "update_model_ids.py")
    assert spec and spec.loader
    updater = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(updater)
    retired_ids = updater.retired_regex(registry["retired"])
    retired = re.compile(
        r"Fable when[ ]available|model:\s*[\"']?(?:claude-)?sonnet|Sonnet \(`xhigh`\)|Sonnet `xhigh`",
        re.MULTILINE,
    )
    # Scan tracked files only: ignored local outputs (for example examples/out/) are not shipped.
    tracked = subprocess.run(
        ["git", "-C", str(ROOT), "ls-files", "-z", "--", "AGENTS.md", "README.md", "docs", "plugins"],
        capture_output=True,
        check=True,
    ).stdout.decode()
    scanned = [
        ROOT / name
        for name in tracked.split("\0")
        if name
        and (
            name in {"AGENTS.md", "README.md"}
            or (name.startswith("docs/") and name.endswith(".md"))
            or (name.startswith("plugins/") and Path(name).suffix in {".md", ".py", ".json", ".toml", ".sh"})
        )
    ]
    assert scanned, "git ls-files returned no files to scan"
    stale = [
        str(p.relative_to(ROOT))
        for p in scanned
        if retired.search(p.read_text()) or retired_ids.search(p.read_text())
    ]
    assert not stale, f"retired model ids or default-to-Fable wording remain in: {stale}"


def test_claude_routing_has_no_sonnet_tier():
    allowed = {"opus", "haiku", "inherit"}
    for agent in sorted(PLUGINS_DIR.glob("*/agents/*.md")):
        match = re.search(r"^model:\s*(\S+)\s*$", agent.read_text(), re.MULTILINE)
        if match:
            assert match.group(1).strip("\"'") in allowed, (
                f"{agent.relative_to(ROOT)}: model {match.group(1)!r} is not in {sorted(allowed)}"
            )
    template = (
        PLUGINS_DIR / "project" / "skills" / "manager-loop" / "assets" / "board-template.md"
    ).read_text()
    parity = template.split("## Parity", 1)[1].split("\n## ", 1)[0]
    claude_cells = [
        row.split("|")[2].strip() for row in parity.splitlines() if row.startswith("| ") and "---" not in row
    ]
    assert claude_cells and not any("Sonnet" in cell for cell in claude_cells), claude_cells
    manager = (PLUGINS_DIR / "project" / "skills" / "manager-loop" / "SKILL.md").read_text()
    assert "| Manager | manager tier" in manager, "the loop manager is mechanical and runs below the lead"


# The owner's tier ladder: tier -> (Claude, Codex, Antigravity), each a model and effort.
# Antigravity names the base id plus a separate effort, never an effort-suffixed id.
TIER_LADDER = {
    "simple": ("Haiku max", "gpt-6-luna max", "gemini-helium medium"),
    "implement": ("Opus medium", "gpt-6.1-terra high", "gemini-helium high"),
    "hard": ("Opus high", "gpt-6.2-sol high", "gemini-4-neon high"),
    "reviewer": ("Opus medium", "gpt-6.2-sol medium", "gemini-4-neon medium"),
    "manager": ("Opus medium", "gpt-6.2-sol medium", "gemini-4-neon medium"),
    "lead": ("Opus xhigh", "gpt-6.2-sol xhigh", "gemini-4-neon xhigh"),
    "frontier": ("Fable xhigh", "gpt-6.3-astra xhigh", "gemini-4-carbon high"),
}


def _table_rows(text: str, header: str) -> dict[str, list[str]]:
    lines = text.split(header, 1)[1].splitlines()
    rows = {}
    for line in lines[2:]:
        if not line.startswith("|"):
            break
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        rows[cells[0]] = cells
    return rows


def test_routing_tables_follow_the_tier_ladder():
    board = (PLUGINS_DIR / "project" / "skills" / "manager-loop" / "assets" / "board-template.md").read_text()
    parity = _table_rows(board, "| Tier | Claude | Codex | Antigravity | Copilot | Notes |")
    router_text = (PLUGINS_DIR / "project" / "skills" / "model-router" / "SKILL.md").read_text()
    router = _table_rows(router_text, "| Tier | Claude Code | OpenAI Codex |")
    router["frontier"] = router["frontier (opt-in only)"]
    fanout = (PLUGINS_DIR / "project" / "skills" / "agent-fanout" / "SKILL.md").read_text()
    routing = _table_rows(fanout, "| Tier | Claude Code | OpenAI Codex |")
    routing["frontier"] = routing["frontier (opt-in only)"]
    for tier, (claude, codex, antigravity) in TIER_LADDER.items():
        assert parity[tier][1:4] == [claude, codex, antigravity], f"board Parity {tier}: {parity[tier][1:4]}"
        for table_name, table in (("model-router", router), ("agent-fanout", routing)):
            if tier == "frontier":
                # model-router and agent-fanout offer Fable and Astra at `high` or `xhigh`; the board pins one effort.
                assert "Fable" in table[tier][1] and "gpt-6.3-astra" in table[tier][2]
            else:
                assert table[tier][1].replace("`", "") == claude, f"{table_name} {tier}: {table[tier][1]}"
                model, effort = codex.split()
                assert model in table[tier][2] and f"`{effort}`" in table[tier][2], (
                    f"{table_name} {tier}: {table[tier][2]}"
                )
            model, effort = antigravity.split()
            assert model in table[tier][3] and f"`{effort}`" in table[tier][3], (
                f"{table_name} {tier} Antigravity: {table[tier][3]}"
            )
    assert "manager" not in parity["lead"][-1], "the manager runs on the manager tier, not the lead"
    assert "frontier (opt-in only)" in router and "frontier (opt-in only)" in routing and "frontier" in parity

    card = (PLUGINS_DIR / "project" / "skills" / "manager-loop" / "assets" / "card-template.md").read_text()
    card_tier = re.search(r"^Tier: (\S+)", card, re.MULTILINE)
    assert card_tier and card_tier.group(1) in parity, "card template tier must be a board Parity tier"


def test_antigravity_ids_are_never_effort_suffixed():
    suffixed = re.compile(
        r"gemini-(?:\d+(?:\.\d+)?-)?(?:neon|carbon|hydrogen|helium)-(?:low|medium|high|xhigh|max)\b"
    )
    tracked = subprocess.run(
        ["git", "-C", str(ROOT), "ls-files", "-z", "--", "AGENTS.md", "README.md", "docs", "plugins"],
        capture_output=True,
        check=True,
    ).stdout.decode()
    stale = [
        name
        for name in filter(None, tracked.split("\0"))
        if Path(name).suffix in {".md", ".toml", ".json", ".py", ".sh"} and suffixed.search((ROOT / name).read_text())
    ]
    assert not stale, f"use the base id plus a separate effort, not a suffixed Antigravity id, in: {stale}"


AGY_ESCALATION = "only when a worker's gate needs more than an allow-list can name"


def _tracked_docs() -> list[Path]:
    tracked = subprocess.run(
        ["git", "-C", str(ROOT), "ls-files", "-z", "--", "AGENTS.md", "README.md", "docs", "plugins"],
        capture_output=True,
        check=True,
    ).stdout.decode()
    return [ROOT / name for name in filter(None, tracked.split("\0")) if Path(name).suffix in {".md", ".toml"}]


def test_agy_permission_bypass_appears_only_in_the_worker_escalation_sentence():
    """``--dangerously-skip-permissions`` is a worker escalation, never a reviewer or default flag."""
    stray = [
        f"{path.relative_to(ROOT)}:{number}"
        for path in _tracked_docs()
        for number, line in enumerate(path.read_text().splitlines(), 1)
        if "--dangerously-skip-permissions" in line and AGY_ESCALATION not in line
    ]
    assert not stray, f"--dangerously-skip-permissions outside the worker-escalation sentence: {stray}"


ANTIGRAVITY_BULLET = "- **Antigravity (`agy`):**"
AGY_COMMAND_RE = re.compile(r"`(agy -p [^`]*)`")
# Modes each skill's headless agy runs use; read-only reviewers and QA agents use plan mode only.
AGY_DISPATCH_MODES = {
    "project/pr-review-toolkit": {"plan"},
    "project/security-audit": {"plan"},
    "grant/grant-review": {"plan"},
    "grant/grant-figure-qa": {"plan"},
    "manuscript/paper-review": {"plan"},
    "manuscript/humanizer": {"plan", "accept-edits"},
    "manuscript/lit-review": {"accept-edits"},
    "figures/figure-qa": {"plan"},
}


def test_every_copilot_dispatch_has_an_antigravity_dispatch():
    """A skill that dispatches a Copilot agent also says how to run it headless on Antigravity."""
    with_copilot = {
        f"{skill.parent.parent.parent.name}/{skill.parent.name}"
        for skill in PLUGINS_DIR.glob("*/skills/*/SKILL.md")
        if any(line.startswith("- **Copilot CLI:**") for line in skill.read_text().splitlines())
    }
    assert with_copilot, "expected skills with a Copilot dispatch bullet"
    assert with_copilot == set(AGY_DISPATCH_MODES), (
        f"Copilot dispatch without a pinned Antigravity dispatch: {sorted(with_copilot - set(AGY_DISPATCH_MODES))}; "
        f"stale entries: {sorted(set(AGY_DISPATCH_MODES) - with_copilot)}"
    )


def _antigravity_bullet(skill_md: Path) -> str:
    lines = [line for line in skill_md.read_text().splitlines() if line.startswith(ANTIGRAVITY_BULLET)]
    assert len(lines) == 1, f"{skill_md.relative_to(ROOT)}: expected one Antigravity dispatch bullet"
    return lines[0]


AGY_SETTINGS_RE = re.compile(r"--settings '(\{.*?\})'")
AGY_READ_BASELINE = {"command(git status)", "command(ls)"}
# Rules a read-only (plan-mode) run may hold: allow-listed commands run unsandboxed,
# so plan mode accepts only known read-only prefixes and exact check-script paths;
# anything new fails by default.
AGY_PLAN_READ_ONLY = {
    "command(git status)",
    "command(ls)",
    "command(git diff)",
    "command(git log)",
    "command(git show)",
    "command(git grep)",
    "command(git ls-files)",
    "command(git check-ignore)",
    "command(gh pr view)",
    "command(gh pr diff)",
    "command(identify)",
    "command(uvx opencite search)",
    "command(uvx opencite canonical)",
}
AGY_PLAN_READ_ONLY_RE = re.compile(
    r"^read_file\([^)]+\)$"
    r"|^command\(uv run --no-project (?:--with \S+ )*python <[^>]+>/\S+\.py\)$"
)
AGY_BRIEF_RULE = "run only the listed commands"
AGY_FAILURE_RULE = "a non-empty `denied_actions` in the result is a failed run"
AGY_HOOK_FAILURE_RULE = (
    "a `step_update` event with state `ERROR` whose message starts with `tool call denied by pre-tool hook` "
    "is also a failed run (hook denials never appear in `denied_actions`)"
)


def _agy_allow_list(command: str) -> list[str]:
    settings = AGY_SETTINGS_RE.search(command)
    assert settings, f"agy -p without a --settings allow-list: {command}"
    allow = json.loads(settings.group(1))["permissions"]["allow"]
    assert allow and all(isinstance(rule, str) for rule in allow), f"empty or malformed allow-list: {command}"
    return allow


def _check_agy_command(label: str, command: str) -> str:
    assert "--dangerously-skip-permissions" not in command, f"{label}: dispatch bypasses permissions: {command}"
    mode = re.search(r"--mode (plan|accept-edits)\b", command)
    assert mode, f"{label}: agy -p without --mode plan or --mode accept-edits: {command}"
    allow = _agy_allow_list(command)
    missing = AGY_READ_BASELINE - set(allow)
    assert not missing, f"{label}: allow-list lacks the read baseline {sorted(missing)}"
    if mode.group(1) == "plan":
        unsafe = [
            rule for rule in allow if rule not in AGY_PLAN_READ_ONLY and not AGY_PLAN_READ_ONLY_RE.match(rule)
        ]
        assert not unsafe, f"{label}: plan-mode allow-list holds write- or code-capable rules {unsafe}"
    return mode.group(1)


@pytest.mark.parametrize("skill", sorted(AGY_DISPATCH_MODES))
def test_antigravity_dispatch_pins_tier_mode_and_read_only_rules(skill):
    plugin, name = skill.split("/")
    bullet = _antigravity_bullet(PLUGINS_DIR / plugin / "skills" / name / "SKILL.md")
    commands = AGY_COMMAND_RE.findall(bullet)
    assert commands, f"{skill}: the Antigravity bullet documents no agy -p command"
    modes = set()
    for command in commands:
        assert "--model gemini-4-neon --effort medium " in command, (
            f"{skill}: reviewer, QA, and collector runs use Neon at medium effort: {command}"
        )
        modes.add(_check_agy_command(skill, command))
    assert modes == AGY_DISPATCH_MODES[skill], f"{skill}: agy -p modes {modes} != {AGY_DISPATCH_MODES[skill]}"
    assert AGY_BRIEF_RULE in bullet, f"{skill}: the brief must say to {AGY_BRIEF_RULE!r}"
    assert AGY_FAILURE_RULE in bullet, f"{skill}: the bullet must say how to recognize a failed run"
    assert AGY_HOOK_FAILURE_RULE in bullet, f"{skill}: the bullet must say a pre-tool hook denial is a failed run"


def test_antigravity_shared_reference_and_worker_recipe():
    reference = (PLUGINS_DIR / "project" / "skills" / "model-router" / "references" / "antigravity-dispatch.md").read_text()
    assert "| reviewer and QA | `--model gemini-4-neon --effort medium` | `Gemini Neon (Medium)` |" in reference
    assert "| implement | `--model gemini-helium --effort high` | `Gemini Helium (High)` |" in reference
    assert "invoke_subagent" in reference and "schedule(" in reference
    assert "The first denied command or file read ends the whole run" in reference
    assert "jq -e '(.denied_actions // []) | length == 0'" in reference
    assert "does not sandbox shell commands" in reference
    assert "Plan mode is what keeps" not in reference
    platforms = (PLUGINS_DIR / "project" / "skills" / "manager-loop" / "references" / "platforms.md").read_text()
    block = platforms[platforms.index("### Antigravity worker") :]
    block = block[block.index("```bash") : block.index("```", block.index("```bash") + 3)]
    assert _check_agy_command("platforms.md Antigravity worker", block.replace("\\\n", " ")) == "accept-edits"
    assert "jq -e '(.denied_actions // []) | length == 0'" in block
    hook_check = (
        "jq -e -s 'all(.[]; (.event == \"step_update\" and .step_update.state == \"ERROR\" and "
        "((.step_update.tool_info.error.message // \"\") | startswith(\"tool call denied by pre-tool hook\"))) | not)' "
        "<evidence>/agy-events.jsonl > /dev/null"
    )
    assert hook_check in block, "the worker recipe must catch PreToolUse hook denials"
    assert hook_check in reference, "the dispatch command shape must catch PreToolUse hook denials"
    assert "absent from `denied_actions`" in reference
    assert "grep -qF 'tool call denied" not in reference + block, "a text grep false-fails on quoted output"


def test_no_doc_claims_plan_mode_alone_keeps_a_run_read_only():
    stale = [str(path.relative_to(ROOT)) for path in _tracked_docs() if "Plan mode is what keeps" in path.read_text()]
    assert not stale, f"plan mode does not sandbox allow-listed commands; reword: {stale}"


def test_retired_tier_names_are_gone():
    retired = re.compile(r"worker-light|worker-hard|intermediate tier|worker tier|worker-tier|Tier: worker\b")
    tracked = subprocess.run(
        ["git", "-C", str(ROOT), "ls-files", "-z", "--", "AGENTS.md", "README.md", "docs", "plugins"],
        capture_output=True,
        check=True,
    ).stdout.decode()
    stale = [
        name
        for name in filter(None, tracked.split("\0"))
        if Path(name).suffix in {".md", ".toml"} and retired.search((ROOT / name).read_text())
    ]
    assert not stale, f"retired tier names remain in: {stale}"


def test_pr_review_panel_contract_is_bounded_and_has_fallback():
    skill = (PLUGINS_DIR / "project" / "skills" / "pr-review-toolkit" / "SKILL.md").read_text()
    protocol = (
        PLUGINS_DIR
        / "project"
        / "skills"
        / "pr-review-toolkit"
        / "references"
        / "review-panel-protocol.md"
    ).read_text()

    assert "project-preflight --format json" in skill
    assert "`gpt-6.2-sol` at `medium` effort" in protocol
    assert "at most three" in protocol
    assert "single" in skill and "inline" in skill
    assert "native_agent_status" in protocol
    assert "account for every" in protocol
    assert "close completed" in protocol


def test_pr_review_seam_lens_is_wired_on_every_surface():
    project = PLUGINS_DIR / "project"
    refs = project / "skills" / "pr-review-toolkit" / "references"
    seam = (refs / "seam-review.md").read_text()
    for verdict in ("`ready`", "`ready-with-fixes`", "`not-ready`"):
        assert verdict in seam
    assert "review-convergence.md" in seam
    assert "seam-review.md" in (project / "skills" / "pr-review-toolkit" / "SKILL.md").read_text()
    assert "seam-review.md" in (refs / "review-rubrics.md").read_text()
    # Codex compatibility: the bounded panel must never run for a seam review.
    assert "the lens is not `seam`" in (refs / "review-panel-protocol.md").read_text()
    for shell in [
        project / "agents" / "pr-review-toolkit.md",
        project / "agents" / "templates" / "pr-review-toolkit.toml",
        project / "agents" / "templates" / "pr-review-toolkit.agent.md",
    ]:
        assert "seam-review.md" in shell.read_text(), f"{shell.relative_to(ROOT)} lacks the seam lens"
    for path in [
        project / "commands" / "epic-dev.md",
        project / "skills" / "epic-dev" / "SKILL.md",
        project / "skills" / "workflow-reference" / "SKILL.md",
        project / "skills" / "manager-loop" / "SKILL.md",
    ]:
        assert "lens `seam`" in path.read_text(), f"{path.relative_to(ROOT)} does not route the epic merge to the seam lens"


def test_manager_loop_requires_a_pr_review_before_every_merge():
    manager = PLUGINS_DIR / "project" / "skills" / "manager-loop"
    skill = (manager / "SKILL.md").read_text()
    gate = next(line for line in skill.splitlines() if "The merge gate:" in line)
    assert "project:pr-review-toolkit" in gate, "the merge gate must require the PR's own review"
    assert "lens `seam`" in gate
    never = skill.split("## Never", 1)[1]
    assert "has not had its own `project:pr-review-toolkit` review" in never
    preamble = (manager / "references" / "plan-pack.md").read_text()
    assert "only after the PR's own `project:pr-review-toolkit` review" in preamble


def test_epic_dev_default_approval_asks_once_before_the_epic_merge():
    project = PLUGINS_DIR / "project"
    for path in [
        project / "commands" / "epic-dev.md",
        project / "skills" / "epic-dev" / "SKILL.md",
        project / "skills" / "workflow-reference" / "SKILL.md",
    ]:
        text = path.read_text()
        rel = path.relative_to(ROOT)
        for stop in (
            "per-phase implementation plan approval",
            "Ask for approval of the",
            "Wait for user to approve the plan",
            "produces the plan, wait for approval",
        ):
            assert stop not in text, f"{rel} still stops for each phase plan: {stop!r}"
        assert "I ask once, before merging the epic" in text, f"{rel} lacks the default line"
        assert "approval_mode" in text, f"{rel} lacks the approval_mode override"

        assert "`per-phase` (the owner approves each phase plan and each phase merge" in text, (
            f"{rel} does not define per-phase as plan and merge approval"
        )
        assert "a missing value means `epic`" in text or "missing means epic" in text, (
            f"{rel} does not default a missing approval_mode"
        )

        assert "Heavyweight-register work the approved epic plan did not name" in text, (
            f"{rel} lacks the unnamed Heavyweight-work stop"
        )
        assert "I ask once, before merging this PR into" in text, (
            f"{rel} lets a single-phase PR merge without the one ask"
        )

    for path in [project / "commands" / "epic-dev.md", project / "skills" / "epic-dev" / "SKILL.md"]:
        merge = path.read_text().split("Squash merge", 1)[1][:400]
        assert "per-phase" in merge, f"{path.relative_to(ROOT)}: phase merge ignores approval_mode"
        assert "single-phase PR" in merge, f"{path.relative_to(ROOT)}: phase merge skips the single-phase ask"

    workflow = (project / "skills" / "workflow-reference" / "SKILL.md").read_text()
    assert "EnterPlanMode" not in workflow, "shared skill names a Claude-only tool"
    plan_mode = next(line for line in workflow.splitlines() if "**Plan mode**" in line)
    assert "per-phase" in plan_mode and "proceeds" in plan_mode


def test_manager_loop_merge_authority_states_the_default():
    manager = PLUGINS_DIR / "project" / "skills" / "manager-loop"
    pack = (manager / "references" / "plan-pack.md").read_text()
    authority = pack.split("4. Merge authority:", 1)[1].split("\n5. ", 1)[0]
    assert "merges every step PR into the epic or integration branch" in authority
    assert "never merges the epic or a release into the base branch" in authority
    assert "step PRs auto-merge into the epic or integration branch" in authority
    assert "I ask once, before merging into <base>" in authority
    skill = (manager / "SKILL.md").read_text()
    assert "where the owner approves each phase" not in skill


def test_pr_workflows_cap_review_rounds_and_link_unblock_rules():
    project = PLUGINS_DIR / "project"
    convergence = (
        project / "skills" / "pr-review-toolkit" / "references" / "review-convergence.md"
    ).read_text()
    assert "at most two review rounds" in convergence
    assert "Never re-review the whole PR" in convergence
    assert "base is the PR branch" in convergence
    assert (project / "skills" / "engineering-loop" / "references" / "unblock-rules.md").exists()

    for path in [
        project / "commands" / "epic-dev.md",
        project / "skills" / "engineering-loop" / "SKILL.md",
        project / "skills" / "epic-dev" / "SKILL.md",
        project / "skills" / "workflow-reference" / "SKILL.md",
    ]:
        text = path.read_text()
        assert "review-convergence.md" in text, f"{path.relative_to(ROOT)} lacks the review cap"
        assert "unblock-rules.md" in text, f"{path.relative_to(ROOT)} lacks unblock rules"


def test_ci_templates_scope_triggers_and_cancel_superseded_runs():
    project = PLUGINS_DIR / "project"
    for path in [
        project / "skills" / "ci-scaffolding" / "references" / "workflow-templates.md",
        project / "templates" / "claude" / "rules" / "ci_cd.md",
        project / "templates" / "cursor" / "core_rules" / "ci_cd.mdc",
        project / "templates" / "github" / "workflows" / "test.yml",
    ]:
        text = path.read_text()
        assert not re.search(r"^on: \[push, pull_request\]", text, re.MULTILINE), (
            f"{path.relative_to(ROOT)} double-triggers on push and pull_request"
        )
        assert "cancel-in-progress" in text, f"{path.relative_to(ROOT)} lacks concurrency"
        assert "paths-ignore" in text, f"{path.relative_to(ROOT)} lacks path scoping"


def test_ci_templates_time_out_every_job():
    yaml = pytest.importorskip("yaml")
    project = PLUGINS_DIR / "project"
    paths = [
        *sorted((project / "templates" / "github" / "workflows").glob("*.yml")),
        *sorted((project / "skills" / "ci-scaffolding").rglob("*.md")),
        project / "templates" / "claude" / "rules" / "ci_cd.md",
        project / "templates" / "cursor" / "core_rules" / "ci_cd.mdc",
    ]
    checked = 0
    for path in paths:
        text = path.read_text()
        blocks = [text] if path.suffix == ".yml" else re.findall(r"```yaml\n(.*?)```", text, re.DOTALL)
        for block in blocks:
            doc = yaml.safe_load(block)
            jobs = doc.get("jobs") if isinstance(doc, dict) else None
            for name, job in (jobs or {}).items():
                if isinstance(job, dict) and "runs-on" in job:
                    checked += 1
                    assert "timeout-minutes" in job, (
                        f"{path.relative_to(ROOT)}: job {name!r} lacks timeout-minutes"
                    )
    assert checked > 10, f"only {checked} CI template jobs found"


def test_github_body_writers_state_semantic_break_exception():
    writers = [
        PLUGINS_DIR / "project" / "commands" / "epic-dev.md",
        PLUGINS_DIR / "project" / "skills" / "engineering-loop" / "SKILL.md",
        PLUGINS_DIR / "project" / "skills" / "epic-dev" / "SKILL.md",
        PLUGINS_DIR / "project" / "skills" / "implementation-planning" / "SKILL.md",
        PLUGINS_DIR
        / "project"
        / "skills"
        / "agent-fanout"
        / "references"
        / "fanout-prompts.md",
        PLUGINS_DIR / "project" / "skills" / "workflow-reference" / "SKILL.md",
    ]
    for path in writers:
        text = path.read_text()
        assert re.search(r"semantic\s+line\s+break", text, re.IGNORECASE), (
            f"{path.relative_to(ROOT)} is missing semantic-line-break guidance"
        )
        assert re.search(r"one\s+source\s+line", text), (
            f"{path.relative_to(ROOT)} is missing GitHub paragraph formatting"
        )


def test_github_validation_uses_contributor_entrypoint():
    script = ROOT / "scripts" / "validate"
    workflow = ROOT / ".github" / "workflows" / "tests.yml"

    assert script.exists(), "missing contributor validation script"
    assert script.stat().st_mode & stat.S_IXUSR, "scripts/validate is not executable"
    assert "./scripts/validate" in workflow.read_text()


def test_codex_agent_templates_are_valid_and_pin_worker_tiers():
    templates = PLUGINS_DIR / "project" / "agents" / "templates"
    parsed = {}
    for path in sorted(templates.glob("*.toml")):
        data = tomllib.loads(path.read_text())
        for key in ("name", "description", "developer_instructions"):
            assert data.get(key), f"{path.relative_to(ROOT)}: missing {key}"
        parsed[data["name"]] = data

    assert parsed["phase-planner"]["model"] == "gpt-6.2-sol"
    assert parsed["phase-planner"]["model_reasoning_effort"] == "xhigh"
    assert parsed["phase-planner"]["sandbox_mode"] == "read-only"
    assert parsed["implementation-worker"]["model"] == "gpt-6.1-terra"
    assert parsed["implementation-worker"]["model_reasoning_effort"] == "high"
    assert parsed["implementation-worker"]["sandbox_mode"] == "workspace-write"


def test_copilot_agent_templates_have_descriptions():
    templates = PLUGINS_DIR / "project" / "agents" / "templates"
    agents = sorted(templates.glob("*.agent.md"))
    assert agents, "project plugin has no Copilot agent templates"
    for path in agents:
        assert _decode_frontmatter_string(path, "description")


def test_copilot_worker_templates_use_cli_tool_names():
    templates = PLUGINS_DIR / "project" / "agents" / "templates"
    planner = (templates / "phase-planner.agent.md").read_text()
    worker = (templates / "implementation-worker.agent.md").read_text()

    for tool in ("view", "glob", "rg"):
        assert f"  - {tool}\n" in planner
    for tool in ("view", "edit", "apply_patch", "bash", "glob", "rg"):
        assert f"  - {tool}\n" in worker
    assert "  - terminal\n" not in worker


def test_version_bump_aborts_before_writing_when_plugin_manifests_drift(tmp_path: Path):
    script = tmp_path / "plugins" / "project" / "scripts" / "project-bump-version"
    script.parent.mkdir(parents=True)
    shutil.copy2(PLUGINS_DIR / "project" / "scripts" / "project-bump-version", script)

    manifests = {
        "plugins/project/.claude-plugin/plugin.json": {
            "name": "project",
            "version": "1.0.0",
        },
        "plugins/project/.codex-plugin/plugin.json": {
            "name": "project",
            "version": "1.0.1",
        },
        "plugins/project/.github/plugin/plugin.json": {
            "name": "project",
            "version": "1.0.0",
        },
        ".claude-plugin/marketplace.json": {
            "version": "2.0.0",
            "plugins": [{"name": "project", "version": "1.0.0"}],
        },
        ".github/plugin/marketplace.json": {
            "metadata": {"version": "2.0.0"},
            "plugins": [{"name": "project", "version": "1.0.0"}],
        },
    }
    for relative, content in manifests.items():
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(content))
    before = {relative: (tmp_path / relative).read_bytes() for relative in manifests}

    result = subprocess.run(
        ["bash", str(script), "project", "patch"],
        cwd=tmp_path,
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 1
    assert "version drift" in result.stderr
    assert all(
        (tmp_path / relative).read_bytes() == content
        for relative, content in before.items()
    )


_REFERENCE_MENTION = re.compile(r"references/([\w.-]+\.md)")


def test_skill_name_matches_directory():
    for skill in sorted(PLUGINS_DIR.glob("*/skills/*/SKILL.md")):
        name = _single_line_frontmatter_value(skill, "name")
        assert name == skill.parent.name, (
            f"{skill.relative_to(ROOT)}: frontmatter name {name!r} != directory {skill.parent.name!r}"
        )


def test_skill_reference_mentions_exist():
    for skill in sorted(PLUGINS_DIR.glob("*/skills/*/SKILL.md")):
        text = skill.read_text()
        for ref in sorted(set(_REFERENCE_MENTION.findall(text))):
            path = skill.parent / "references" / ref
            assert path.exists(), (
                f"{skill.relative_to(ROOT)}: mentions references/{ref} but "
                f"{path.relative_to(ROOT)} does not exist"
            )


@pytest.mark.parametrize("plugin", PLUGINS)
def test_copilot_component_paths_exist(plugin):
    manifest = _load(PLUGINS_DIR / plugin / ".github/plugin/plugin.json")
    for key in ("commands", "skills", "agents"):
        values = manifest.get(key, [])
        if isinstance(values, str):
            values = [values]
        for value in values:
            path = PLUGINS_DIR / plugin / value
            assert path.exists(), f"{plugin}: Copilot {key} path does not exist: {value}"
            if key == "agents":
                assert list(path.glob("*.agent.md")), (
                    f"{plugin}: Copilot agents path has no .agent.md files: {value}"
                )


# (plugin, agent-stem, skill) for agents that follow the review-subagent pattern, plus
# worker agents whose skill name differs. Each agent must guard on, and its skill must
# contain, a procedure file, and each ships Codex and Copilot templates.
AGENT_SHELLS = [
    ("grant", "grant-review", "grant-review"),
    ("grant", "grant-figure-qa", "grant-figure-qa"),
    ("manuscript", "paper-review", "paper-review"),
    ("manuscript", "humanizer", "humanizer"),
    ("project", "security-audit", "security-audit"),
    ("figures", "figure-qa", "figure-qa"),
    ("manuscript", "lit-strand-collector", "lit-review"),
]

_GUARD = re.compile(r'test -f "\$REF/([A-Za-z0-9._-]+\.md)"')


@pytest.mark.parametrize("plugin,stem,skill", AGENT_SHELLS)
def test_agent_guard_points_at_existing_procedure(plugin, stem, skill):
    agent = PLUGINS_DIR / plugin / "agents" / f"{stem}.md"
    assert agent.exists(), f"missing agent shell: {agent.relative_to(ROOT)}"
    text = agent.read_text()

    m = _GUARD.search(text)
    assert m, f"{stem}: agent shell has no 'test -f \"$REF/<procedure>.md\"' guard"
    procedure = PLUGINS_DIR / plugin / "skills" / skill / "references" / m.group(1)
    assert procedure.exists(), (
        f"{stem}: guard names {m.group(1)} but {procedure.relative_to(ROOT)} does not exist"
    )

    front = text.split("---", 2)
    assert len(front) >= 3, f"{stem}: agent shell missing YAML frontmatter"
    assert f"invoked by the {skill} skill" in front[1].lower(), (
        f"{stem}: agent description is not scoped to 'invoked by the {skill} skill'"
    )
    for template in (f"{stem}.toml", f"{stem}.agent.md"):
        path = PLUGINS_DIR / plugin / "agents" / "templates" / template
        assert path.exists(), f"{stem}: missing template {path.relative_to(ROOT)}"
    skill_md = (PLUGINS_DIR / plugin / "skills" / skill / "SKILL.md").read_text()
    assert f'subagent_type: "{plugin}:{stem}"' in skill_md, f"{skill}: no Claude dispatch to {plugin}:{stem}"


DISPATCH_RE = re.compile(r'subagent_type:\s*"([^"]+)"')


def _dispatching_skills() -> list[tuple[str, Path, str]]:
    found = []
    for plugin in PLUGINS:
        for skill_md in sorted((PLUGINS_DIR / plugin / "skills").glob("*/SKILL.md")):
            for target in DISPATCH_RE.findall(skill_md.read_text()):
                found.append((plugin, skill_md, target))
    return found


def test_claude_dispatch_targets_are_namespaced_and_exist():
    """Claude Code registers plugin agents as ``<plugin>:<agent>``.

    A bare agent name never resolves, so the primary dispatch path silently
    degrades to the inline fallback. Every ``subagent_type`` string in a skill
    must carry a plugin namespace and point at a shipped agent file. A target in
    another plugin is allowed only when that plugin ships the agent; the skill must
    then say what to do when that plugin is not installed.
    """
    dispatches = _dispatching_skills()
    assert dispatches, "expected at least one dispatching skill"
    for plugin, skill_md, target in dispatches:
        rel = skill_md.relative_to(ROOT)
        assert ":" in target, f"{rel}: subagent_type {target!r} is not namespaced"
        target_plugin, agent = target.split(":", 1)
        assert target_plugin in PLUGINS, f"{rel}: subagent_type {target!r} names unknown plugin {target_plugin!r}"
        if target_plugin != plugin:
            assert f"`{target_plugin}` plugin is installed" in skill_md.read_text(), (
                f"{rel}: cross-plugin dispatch to {target!r} has no not-installed fallback"
            )
        agent_file = PLUGINS_DIR / target_plugin / "agents" / f"{agent}.md"
        assert agent_file.is_file(), f"{rel}: subagent_type {target!r} has no agent at {agent_file.relative_to(ROOT)}"


def test_claude_dispatch_uses_agent_tool_name():
    """The subagent tool is ``Agent``; ``Task(subagent_type ...)`` is the pre-rename form."""
    stale = []
    for path in sorted(PLUGINS_DIR.rglob("*.md")):
        if "Task(subagent_type" in path.read_text():
            stale.append(str(path.relative_to(ROOT)))
    assert not stale, f"stale Task(subagent_type ...) dispatch in: {stale}"


_QUALIFIED_SKILL_RE = re.compile(r"`([a-z0-9-]+:[a-z0-9-]+)`")
_WIKI_SKILL_RE = re.compile(r"\[\[[a-z0-9-]+\]\]")


def test_shared_skill_docs_use_portable_cross_skill_references():
    """Shared skill docs must not encode one host's skill-link syntax."""
    known = {
        f"{skill.parent.parent.parent.name}:{skill.parent.name}"
        for skill in PLUGINS_DIR.glob("*/skills/*/SKILL.md")
    }
    violations = []
    unknown = []
    for path in sorted(PLUGINS_DIR.glob("*/skills/*/SKILL.md")):
        text = path.read_text()
        if "Skill tool" in text or _WIKI_SKILL_RE.search(text):
            violations.append(str(path.relative_to(ROOT)))
        unknown.extend(
            (str(path.relative_to(ROOT)), ref)
            for ref in _QUALIFIED_SKILL_RE.findall(text)
            if ref.split(":", 1)[0] in PLUGINS and ref not in known
        )

    assert not violations, (
        "shared skill docs contain host-specific or wiki-link cross-references: "
        f"{violations}"
    )
    assert not unknown, f"unknown qualified skill references: {unknown}"


def test_no_plugin_has_top_level_bin_directory():
    # claude.ai chat and Cowork refuse to install a plugin with a top-level
    # bin/ directory (claude.com/docs/plugins/platform-support).
    offenders = sorted(p.name for p in PLUGINS_DIR.iterdir() if (p / "bin").exists())
    assert offenders == []


def test_project_script_references_resolve_to_executables():
    # Commands, skills, agent templates, and docs call helpers by absolute
    # path, never from PATH, so every referenced scripts/project-* file must
    # exist and be executable, and no old bin/ path may remain.
    project = PLUGINS_DIR / "project"
    scripts_dir = project / "scripts"
    sources = [
        p
        for p in sorted(project.rglob("*"))
        if p.suffix in {".md", ".toml"}
        and "templates" not in p.relative_to(project).parts[:1]
    ]
    sources += sorted((ROOT / "docs").rglob("*.md"))
    referenced: set[str] = set()
    stale: list[str] = []
    for source in sources:
        text = source.read_text()
        for name in re.findall(
            r"(?:^|[/\s`(])scripts/(project-[A-Za-z0-9_.-]+)", text, re.MULTILINE
        ):
            referenced.add(name.rstrip("."))
        if re.search(r"(?:^|[/\s`(])bin/project-", text, re.MULTILINE):
            stale.append(str(source.relative_to(ROOT)))
    assert referenced, "expected references to scripts/project-*"
    for name in sorted(referenced):
        script = scripts_dir / name
        assert script.is_file(), f"referenced script missing: {name}"
        assert os.access(script, os.X_OK), f"referenced script not executable: {name}"
    assert stale == []


def test_project_plugin_root_placeholder_is_defined_where_used():
    # Codex and Copilot give skills no plugin-root variable, so each file that
    # uses <project-plugin-root> must say how to resolve it.
    skills = PLUGINS_DIR / "project" / "skills"
    undefined = [
        str(p.relative_to(skills))
        for p in sorted(skills.rglob("*.md"))
        if "<project-plugin-root>" in p.read_text()
        and "parent of the `skills/` directory" not in p.read_text()
    ]
    assert undefined == []


# Antigravity custom-agent capability names verified on agy 1.5.27
# (.context/antigravity-onboarding.md, "Native agents"). An unknown name stops
# the agent before it starts, and the init-event names list_dir, grep_search,
# and find_by_name grant nothing, so templates use only these (manage_task is
# implied by run_command).
AGY_AGENT_TOOLS = {"read_file", "edit_file", "write_file", "run_command", "manage_task", "send_message"}
AGY_AGENT_TIERS = {"inherit", "flash_lite", "flash", "pro"}
AGY_BUILTIN_AGENTS = {"self", "browser", "research", "deepagent", "review-agent"}
# Reviewers, QA agents, and auditors: read-only by instruction, like the Claude
# agents that hold Bash. They may run commands in the sandbox but hold no edit tool.
AGY_READ_ONLY_AGENTS = {
    "pr-review-toolkit",
    "security-audit",
    "grant-review",
    "grant-figure-qa",
    "paper-review",
    "figure-qa",
    "dependency-auditor",
    "release-prep",
}
AGY_READ_ONLY_TOOLS = {"read_file", "run_command", "manage_task", "send_message"}
AGY_INSTALLER = PLUGINS_DIR / "project" / "scripts" / "project-install-agy-agents"


def _agy_agent_templates() -> list[Path]:
    return sorted(PLUGINS_DIR.glob("*/antigravity/agents/*.md"))


def test_every_claude_agent_has_an_antigravity_template():
    claude = {
        f"{agent.parents[1].name}/{agent.stem}" for agent in PLUGINS_DIR.glob("*/agents/*.md")
    }
    native = {f"{t.parents[2].name}/{t.stem}" for t in _agy_agent_templates()}
    assert claude, "expected Claude agents under plugins/*/agents/"
    assert claude == native, (
        f"missing Antigravity templates: {sorted(claude - native)}; "
        f"templates without a Claude agent: {sorted(native - claude)}"
    )
    assert not list(PLUGINS_DIR.glob("*/agents/**/antigravity")), (
        "Antigravity templates must not live under agents/, which Claude Code scans"
    )


@pytest.mark.parametrize("template", _agy_agent_templates(), ids=lambda p: f"{p.parents[2].name}/{p.stem}")
def test_antigravity_agent_template_frontmatter(template: Path):
    import yaml

    rel = template.relative_to(ROOT)
    match = FRONTMATTER.match(template.read_text())
    assert match, f"{rel}: missing YAML frontmatter"
    meta = yaml.safe_load(match.group("body"))
    assert meta["name"] == template.stem, f"{rel}: name {meta['name']!r} must equal the file name"
    assert meta["name"] not in AGY_BUILTIN_AGENTS, f"{rel}: name clashes with a built-in agy agent"
    assert isinstance(meta.get("description"), str) and meta["description"].strip(), f"{rel}: empty description"
    assert meta.get("subagent") is True, f"{rel}: subagent must be true"
    assert meta.get("mainAgent") is False, f"{rel}: mainAgent must be false"
    assert meta.get("model") in AGY_AGENT_TIERS, f"{rel}: model {meta.get('model')!r} is not an agy tier"
    assert "effort" not in meta, f"{rel}: agy ignores effort; tiers cannot pin it"
    tools = meta.get("tools")
    assert isinstance(tools, list) and tools, f"{rel}: tools must be a non-empty YAML list"
    assert set(tools) <= AGY_AGENT_TOOLS, f"{rel}: unknown tool names {sorted(set(tools) - AGY_AGENT_TOOLS)}"
    assert "read_file" in tools and "send_message" in tools, f"{rel}: needs read_file and send_message"
    if "run_command" in tools:
        assert meta.get("commandExecutionPolicy") == "sandbox", f"{rel}: run_command needs the sandbox policy"
    if meta["name"] in AGY_READ_ONLY_AGENTS:
        assert set(tools) <= AGY_READ_ONLY_TOOLS, f"{rel}: read-only agent has edit or write tools"


def test_antigravity_read_only_set_matches_templates():
    names = {t.stem for t in _agy_agent_templates()}
    assert AGY_READ_ONLY_AGENTS <= names


def test_agy_agent_installer_is_executable_and_documented():
    assert AGY_INSTALLER.stat().st_mode & stat.S_IXUSR, "project-install-agy-agents is not executable"
    dispatch = (PLUGINS_DIR / "project/skills/model-router/references/antigravity-dispatch.md").read_text()
    assert "## Native agents" in dispatch and "project-install-agy-agents" in dispatch
    rules = (ROOT / ".rules/cross-agent-compatibility.md").read_text()
    assert "antigravity/agents/" in rules and "project-install-agy-agents" in rules


def test_antigravity_bullets_offer_native_agents_without_replacing_headless_runs():
    """Every skill whose plugin ships native agents mentions the opt-in installer and the tier limit."""
    plugins_with_templates = {t.parents[2].name for t in _agy_agent_templates()}
    checked = 0
    for skill in PLUGINS_DIR.glob("*/skills/*/SKILL.md"):
        plugin = skill.parents[2].name
        if plugin not in plugins_with_templates or not any(
            line.startswith(ANTIGRAVITY_BULLET) for line in skill.read_text().splitlines()
        ):
            continue
        bullet = _antigravity_bullet(skill)
        if "agy -p" not in bullet:
            continue
        rel = skill.relative_to(ROOT)
        assert "project-install-agy-agents" in bullet, f"{rel}: Antigravity bullet omits the native-agent installer"
        assert "invoke_subagent" in bullet and "headless recipe" in bullet, (
            f"{rel}: bullet must document native invoke_subagent pinning and keep enforced read-only runs headless"
        )
        assert "exact-tier and enforced read-only" not in bullet, (
            f"{rel}: bullet contradicts native invoke_subagent exact-tier pinning"
        )
        checked += 1
    assert checked >= 8, f"expected at least 8 Antigravity dispatch bullets, checked {checked}"


AGY_INSTALLED_PLUGINS = "~/.gemini/config/plugins/"
BACKTICKED = re.compile(r"`([^`\s]+)`")


def _missing_template_paths(plugin: str, body: str) -> list[str]:
    """Paths and reference names a native template body names that do not exist in the repo.

    `~/.gemini/config/plugins/<p>/...` maps to `plugins/<p>/...`; other relative paths
    with a slash are plugin-relative; a bare `*.md` (or `references/<x>.md`) must be in
    one of the `references/` directories the body names.
    """
    missing: list[str] = []
    reference_dirs: list[Path] = []
    bare: list[str] = []
    for token in sorted(set(BACKTICKED.findall(body))):
        if token.startswith(("/", "<")) or token == "references/":
            continue
        if token.startswith("references/") and token.endswith(".md"):
            bare.append(token.removeprefix("references/"))
            continue
        if "/" not in token:
            if token.endswith(".md"):
                bare.append(token)
            continue
        if token.startswith(AGY_INSTALLED_PLUGINS):
            path = ROOT / "plugins" / token.removeprefix(AGY_INSTALLED_PLUGINS)
        elif token.startswith("plugins/"):
            path = ROOT / token
        else:
            path = PLUGINS_DIR / plugin / token
        if not path.exists():
            missing.append(token)
        elif path.is_dir() and path.name == "references":
            reference_dirs.append(path)
    for name in bare:
        if not any((d / name).is_file() for d in reference_dirs):
            missing.append(name)
    return missing


def _template_body(template: Path) -> str:
    text = template.read_text()
    match = FRONTMATTER.match(text)
    assert match, f"{template.relative_to(ROOT)}: missing YAML frontmatter"
    return text[match.end() :]


@pytest.mark.parametrize("template", _agy_agent_templates(), ids=lambda p: f"{p.parents[2].name}/{p.stem}")
def test_antigravity_template_paths_exist(template: Path):
    missing = _missing_template_paths(template.parents[2].name, _template_body(template))
    assert not missing, f"{template.relative_to(ROOT)} names paths that do not exist: {missing}"


def test_antigravity_template_path_check_catches_a_renamed_reference():
    template = PLUGINS_DIR / "project" / "antigravity" / "agents" / "pr-review-toolkit.md"
    body = _template_body(template)
    assert "`review-procedure.md`" in body
    assert "`~/.gemini/config/plugins/project/skills/pr-review-toolkit/references/`" in body
    renamed = body.replace("`review-procedure.md`", "`review-procedur.md`")
    assert _missing_template_paths("project", renamed) == ["review-procedur.md"]
    mutated = renamed.replace(
        "plugins/project/skills/pr-review-toolkit/references/", "plugins/project/skills/pr-review-tools/references/"
    )
    missing = _missing_template_paths("project", mutated)
    assert "review-procedur.md" in missing
    assert "~/.gemini/config/plugins/project/skills/pr-review-tools/references/" in missing
    assert "plugins/project/skills/pr-review-tools/references/" in missing


def test_hed_annotation_skill_contract():
    """The HED skill reads the served schemas, respects limits, and states its gaps."""
    hed = PLUGINS_DIR / "neuroinformatics" / "skills" / "hed-annotation"
    skill = (hed / "SKILL.md").read_text()
    api = (hed / "references" / "hed-api.md").read_text()

    for endpoint in ("/v1/health", "/v1/schemas", "/v1/validate", "/v1/suggest"):
        assert endpoint in skill and endpoint in api, endpoint
    assert "at most 100 strings" in skill
    assert "at most 50 queries" in skill
    assert "Retry-After" in skill and "retry once" in skill
    assert "UNKNOWN_SCHEMA" in skill and "details.allowed" in skill
    assert "stop and tell the user" in skill
    assert "Definitions" in skill and "placeholders" in skill
    # Suggestions are candidates; only validated strings are results.
    assert "Every tag you report appeared in a string that `/v1/validate` accepted" in skill
    assert "A suggestion is never a result until it is validated" in skill
    # Privacy: say where strings go, and ask before sending confidential text.
    assert "HED strings and queries are sent to `hedtools.org`" in skill
    assert "Ask the user before sending anything identifying or confidential" in skill
    assert "PLACEHOLDER_INVALID" in api and "PLACEHOLDER_INVALID" in skill
    # Versions come from /v1/schemas; the skill itself never names one.
    body = FRONTMATTER.sub("", skill)
    assert not re.search(r"\b\d+\.\d+\.\d+\b", body), "SKILL.md hard-codes a schema version"
    assert "references/hed-api.md" in skill


def test_experiment_design_hed_example_has_no_invalid_key_tag():
    """`Key/Left` is not a HED tag; the public engine rejects it with TAG_INVALID."""
    skill = (PLUGINS_DIR / "neuroinformatics" / "skills" / "experiment-design" / "SKILL.md").read_text()
    assert "Key/Left" not in skill


@pytest.mark.parametrize(
    "plugin", sorted(p.name for p in PLUGINS_DIR.iterdir() if (p / ".claude-plugin" / "plugin.json").exists())
)
def test_agents_and_readme_list_each_plugin_at_its_manifest_version(plugin):
    """AGENTS.md and the README plugin table must name the version in the plugin's manifest, exactly once each."""
    version = json.loads((PLUGINS_DIR / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
    agents = (ROOT / "AGENTS.md").read_text()
    readme = (ROOT / "README.md").read_text()
    agents_hits = re.findall(rf"\*\*{re.escape(plugin)}\*\* \(v([0-9][^)]*)\)", agents)
    readme_hits = re.findall(rf"^\| \*\*{re.escape(plugin)}\*\* \| ([^|]+?) \|", readme, re.MULTILINE)
    assert agents_hits == [version], f"AGENTS.md lists {plugin} at {agents_hits}, manifest says {version}"
    assert readme_hits == [version], f"README.md table lists {plugin} at {readme_hits}, manifest says {version}"
