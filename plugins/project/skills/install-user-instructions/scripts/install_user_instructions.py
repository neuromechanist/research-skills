#!/usr/bin/env python3
"""Preview or install a managed user-instruction block across agent tools."""

from __future__ import annotations

import argparse
import dataclasses
import difflib
import os
import re
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

START = "<!-- research-skills:global-instructions:start -->"
END = "<!-- research-skills:global-instructions:end -->"
SUPPORTED = ("claude", "codex", "copilot", "cursor", "antigravity")
# Antigravity (agy) truncates any rule file above this many bytes, counted after
# it expands `@[label](path)` includes.
AGY_RULE_FILE_LIMIT = 24_000
# An `@[label](path)` include, which agy expands before applying that limit.
AGY_INCLUDE = re.compile(r"@\[[^\]]*\]\([^)]+\)")
# Other global rule files agy may load next to ~/.gemini/GEMINI.md; its docs
# list them as alternatives without a precedence rule.
AGY_ALTERNATIVES = (
    Path(".gemini") / "AGENTS.md",
    Path(".gemini") / "config" / "AGENTS.md",
    Path(".gemini") / "config" / "GEMINI.md",
)


@dataclass(frozen=True)
class Target:
    system: str
    path: Path | None
    note: str = ""
    warnings: tuple[str, ...] = ()
    byte_limit: int | None = None


def parse_systems(raw: str) -> list[str]:
    systems: list[str] = []
    for item in raw.split(","):
        name = item.strip().lower()
        if not name:
            continue
        if name not in SUPPORTED:
            choices = ", ".join(SUPPORTED)
            raise ValueError(f"unsupported system {name!r}; choose from: {choices}")
        if name not in systems:
            systems.append(name)
    if not systems:
        raise ValueError("select at least one system")
    return systems


def env_home(name: str, default: Path) -> Path:
    value = os.environ.get(name)
    return Path(value).expanduser() if value else default


def resolve_targets(systems: list[str], home: Path) -> list[Target]:
    targets: list[Target] = []
    for system in systems:
        if system == "claude":
            root = env_home("CLAUDE_CONFIG_DIR", home / ".claude")
            targets.append(Target(system, root / "CLAUDE.md"))
        elif system == "codex":
            root = env_home("CODEX_HOME", home / ".codex")
            override = root / "AGENTS.override.md"
            note = (
                f"non-empty override detected and takes precedence: {override}"
                if override.is_file() and override.stat().st_size > 0
                else ""
            )
            targets.append(Target(system, root / "AGENTS.md", note))
        elif system == "copilot":
            root = env_home("COPILOT_HOME", home / ".copilot")
            targets.append(Target(system, root / "copilot-instructions.md"))
        elif system == "antigravity":
            targets.append(
                Target(
                    system,
                    home / ".gemini" / "GEMINI.md",
                    "shared with Gemini CLI, which also reads ~/.gemini/GEMINI.md",
                    agy_alternative_warnings(home),
                    AGY_RULE_FILE_LIMIT,
                )
            )
        else:
            targets.append(
                Target(
                    system,
                    None,
                    "paste the managed content into Cursor Settings > Rules",
                )
            )
    return targets


def agy_alternative_warnings(home: Path) -> tuple[str, ...]:
    """Report other agy global rule files that may load next to GEMINI.md.

    agy's docs list these files as alternatives without a precedence rule, so
    whether several load at once is unverified: warn, never refuse.
    """
    warnings: list[str] = []
    for relative in AGY_ALTERNATIVES:
        path = home / relative
        if not path.is_file():
            continue
        text = path.read_bytes().decode("utf-8", errors="replace")
        if START in text or END in text:
            warnings.append(
                f"{path} already holds the managed block; agy may also load it "
                "(its docs list these files as alternatives without a precedence "
                "rule), so remove one copy to avoid loading the rules twice"
            )
        elif text.strip():
            warnings.append(
                f"{path} is not empty and agy may also load it (its docs list "
                "these files as alternatives without a precedence rule); move any "
                "general rules it repeats into the managed block to avoid double "
                "loading"
            )
    return tuple(warnings)


def managed_block(template: str) -> str:
    body = template.strip()
    if START in body or END in body:
        raise ValueError("template must not contain managed-block markers")
    return f"{START}\n{body}\n{END}"


def update_content(existing: str, block: str) -> str:
    start_count = existing.count(START)
    end_count = existing.count(END)
    if start_count != end_count or start_count > 1:
        raise ValueError("target has unmatched or repeated managed-block markers")
    if start_count == 1:
        start = existing.index(START)
        end = existing.index(END, start) + len(END)
        return existing[:start] + block + existing[end:]
    if not existing:
        return block + "\n"
    separator = (
        "" if existing.endswith("\n\n") else "\n" if existing.endswith("\n") else "\n\n"
    )
    return existing + separator + block + "\n"


def show_diff(path: Path, existing: str, proposed: str) -> None:
    before = str(path) if existing else "/dev/null"
    diff = difflib.unified_diff(
        existing.splitlines(keepends=True),
        proposed.splitlines(keepends=True),
        fromfile=before,
        tofile=str(path),
    )
    sys.stdout.writelines(diff)


def atomic_write(path: Path, content: bytes) -> None:
    """Replace path atomically while retaining an existing file's mode."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=path.parent,
            prefix=f".{path.name}.",
            delete=False,
        ) as handle:
            temporary = Path(handle.name)
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        if path.exists():
            temporary.chmod(path.stat().st_mode & 0o777)
        os.replace(temporary, path)
        temporary = None
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def parser() -> argparse.ArgumentParser:
    default_template = (
        Path(__file__).resolve().parents[1] / "assets" / "global-instructions.md"
    )
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("--systems", required=True, help="comma-separated system names")
    result.add_argument("--template", type=Path, default=default_template)
    result.add_argument(
        "--home",
        type=Path,
        default=Path.home(),
        help=(
            "base home for default targets; CLAUDE_CONFIG_DIR, CODEX_HOME, and "
            "COPILOT_HOME take precedence; Antigravity always uses <home>/.gemini"
        ),
    )
    result.add_argument("--apply", action="store_true", help="write approved changes")
    result.add_argument(
        "--check", action="store_true", help="exit 1 when changes are needed"
    )
    return result


def main() -> int:
    args = parser().parse_args()
    if args.apply and args.check:
        print("ERROR: --apply and --check are mutually exclusive", file=sys.stderr)
        return 2
    try:
        systems = parse_systems(args.systems)
        template = args.template.read_text()
        block = managed_block(template)
        targets = resolve_targets(systems, args.home.expanduser())
    except (OSError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2

    # Validate every selected target before printing or writing any of them,
    # so one failing target never leaves the others half applied.
    plans: list[tuple[Target, str, str]] = []
    for target in targets:
        if target.path is None:
            plans.append((target, "", ""))
            continue
        path = target.path
        try:
            if path.is_symlink():
                raise ValueError(
                    f"target is a symlink; replace it explicitly before applying: {path}"
                )
            existing = path.read_bytes().decode("utf-8") if path.exists() else ""
            proposed = update_content(existing, block)
            size = len(proposed.encode("utf-8"))
            if target.byte_limit is not None and size > target.byte_limit:
                raise ValueError(
                    f"{path} would be {size} bytes, above the {target.byte_limit}-byte "
                    "per-file limit (agy truncates larger rule files, counting them "
                    "after expanding @[label](path) includes); shorten the "
                    "template or the existing content, or move rules into "
                    "~/.gemini/config/rules/*.md"
                )
        except (OSError, ValueError) as error:
            print(f"ERROR: {target.system}: {error}", file=sys.stderr)
            return 2
        if target.byte_limit is not None and AGY_INCLUDE.search(proposed):
            include_warning = (
                f"{path} uses @[label](path) includes; agy counts the "
                f"{target.byte_limit}-byte limit after expanding them, so check "
                "the included files' sizes too"
            )
            target = dataclasses.replace(
                target, warnings=(*target.warnings, include_warning)
            )
        plans.append((target, existing, proposed))

    changed = False
    for target, existing, proposed in plans:
        if target.path is None:
            print(f"SYSTEM={target.system} STATUS=manual NOTE={target.note}")
            print(block)
            continue

        path = target.path
        status = (
            "current" if existing == proposed else "updated" if existing else "created"
        )
        mode = "apply" if args.apply else "preview"
        print(f"SYSTEM={target.system} TARGET={path} STATUS={status} MODE={mode}")
        if target.note:
            print(f"NOTE={target.note}")
        for warning in target.warnings:
            print(f"WARNING={warning}")
        if existing == proposed:
            continue
        changed = True
        if args.apply:
            try:
                atomic_write(path, proposed.encode("utf-8"))
            except OSError as error:
                print(f"ERROR: {target.system}: {error}", file=sys.stderr)
                return 2
        else:
            show_diff(path, existing, proposed)

    if args.check and changed:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
