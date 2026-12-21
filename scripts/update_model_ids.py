#!/usr/bin/env python3
"""Keep model ids current against the providers' model lists.

Reads ``scripts/model_registry.json``: one entry per model family with a version
pattern and the id the repository currently uses. For each provider whose key is
set (or whose list is given with ``--from-file``), finds the highest version that
matches each family's pattern. The ``google`` provider has no API key: its list
comes from ``agy models`` (the Antigravity CLI, signed in), whose plain-text rows
carry effort-suffixed ids that are reduced to base ids. A provider marked
``optional`` in the registry (``google``, since CI has no ``agy``) is skipped with
a note when unavailable (``agy`` not on ``PATH``, or ``agy models`` failing, timing
out, or listing nothing), and that skip does not make the check incomplete. When a family has a newer id, ``--apply``:

1. replaces every exact occurrence of the old id with the new one in the tracked
   files the registry's ``scan`` globs match (fnmatch, so ``plugins/*.md`` matches
   at any depth);
2. records the new id as ``current`` and adds the old id to ``retired``;
3. bumps the patch version of every plugin with a changed file outside its
   ``tests/`` directory, the marketplace version once, and ``CITATION.cff``;
4. regenerates ``docs/reference/`` with ``scripts/gen_docs_reference.py`` when the
   repository has both, because those pages print plugin versions and model ids.
   That step needs PyYAML, so run ``--apply`` with ``uv run --with pyyaml``.

Without ``--apply`` it only reports. Writes a Markdown summary with ``--summary``,
and ``changed`` and ``incomplete`` (a required provider skipped or a family
unmatched) to ``$GITHUB_OUTPUT`` when that variable is set; ``--strict`` exits 1 when incomplete.

Usage:
  update_model_ids.py [--apply] [--strict] [--summary PATH] [--from-file PROVIDER=PATH ...]
"""

from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = "scripts/model_registry.json"
USER_AGENT = "research-skills-model-check"
MARKETPLACES = (".claude-plugin/marketplace.json", ".github/plugin/marketplace.json")
PLUGIN_MANIFESTS = (
    ".claude-plugin/plugin.json",
    ".codex-plugin/plugin.json",
    ".github/plugin/plugin.json",
)


class UpdateError(RuntimeError):
    """A condition the run cannot recover from; the message says what to fix."""


# --- provider lists -----------------------------------------------------------


def _get_json(url: str, headers: dict[str, str]) -> dict:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, **headers})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


ANTHROPIC_API = "https://api.anthropic.com"
JWT_BEARER = "urn:ietf:params:oauth:grant-type:jwt-bearer"


def _post_json(url: str, body: dict) -> dict:
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode(),
        headers={"User-Agent": USER_AGENT, "content-type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def anthropic_credential(env: dict[str, str]) -> str | None:
    """Bearer credential in the SDK's precedence order, or None when none is configured.

    ``ANTHROPIC_API_KEY``, then ``ANTHROPIC_AUTH_TOKEN``, then Workload Identity
    Federation: ``ANTHROPIC_FEDERATION_RULE_ID`` + ``ANTHROPIC_ORGANIZATION_ID`` +
    ``ANTHROPIC_IDENTITY_TOKEN_FILE`` (or ``ANTHROPIC_IDENTITY_TOKEN``), with optional
    ``ANTHROPIC_SERVICE_ACCOUNT_ID`` and ``ANTHROPIC_WORKSPACE_ID``, exchanged at
    ``POST /v1/oauth/token`` for a short-lived access token.
    """
    for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        if env.get(name):
            return env[name]
    rule, org = (
        env.get("ANTHROPIC_FEDERATION_RULE_ID"),
        env.get("ANTHROPIC_ORGANIZATION_ID"),
    )
    token_file, token = (
        env.get("ANTHROPIC_IDENTITY_TOKEN_FILE"),
        env.get("ANTHROPIC_IDENTITY_TOKEN"),
    )
    if not (rule and org and (token_file or token)):
        return None
    try:
        assertion = Path(token_file).read_text().strip() if token_file else token
    except OSError as error:
        raise UpdateError(
            f"anthropic: cannot read ANTHROPIC_IDENTITY_TOKEN_FILE: {error}"
        ) from error
    if not assertion:
        raise UpdateError("anthropic: the identity token is empty")
    body = {
        "grant_type": JWT_BEARER,
        "assertion": assertion,
        "federation_rule_id": rule,
        "organization_id": org,
    }
    for field, name in (
        ("service_account_id", "ANTHROPIC_SERVICE_ACCOUNT_ID"),
        ("workspace_id", "ANTHROPIC_WORKSPACE_ID"),
    ):
        if env.get(name):
            body[field] = env[name]
    try:
        return _post_json(f"{ANTHROPIC_API}/v1/oauth/token", body)["access_token"]
    except (urllib.error.URLError, KeyError, ValueError) as error:
        raise UpdateError(
            f"anthropic: federation token exchange failed ({error}); the Console's authentication history shows the deny reason"
        ) from error


TOKEN_EXCHANGE = "urn:ietf:params:oauth:grant-type:token-exchange"


def _identity_token(env: dict[str, str], prefix: str) -> str:
    """The IdP JWT from ``<prefix>_IDENTITY_TOKEN_FILE`` or ``<prefix>_IDENTITY_TOKEN``."""
    token_file, token = (
        env.get(f"{prefix}_IDENTITY_TOKEN_FILE"),
        env.get(f"{prefix}_IDENTITY_TOKEN"),
    )
    provider = prefix.lower()
    try:
        assertion = Path(token_file).read_text().strip() if token_file else token
    except OSError as error:
        raise UpdateError(
            f"{provider}: cannot read {prefix}_IDENTITY_TOKEN_FILE: {error}"
        ) from error
    if not assertion:
        raise UpdateError(f"{provider}: the identity token is empty")
    return assertion


def openai_credential(env: dict[str, str]) -> str | None:
    """``OPENAI_API_KEY``, else Workload Identity Federation.

    Federation needs ``OPENAI_IDENTITY_PROVIDER_ID``, ``OPENAI_SERVICE_ACCOUNT_ID``, and
    ``OPENAI_IDENTITY_TOKEN_FILE`` (or ``OPENAI_IDENTITY_TOKEN``); the JWT is exchanged at
    ``POST https://auth.openai.com/oauth/token`` (RFC 8693 token exchange).
    """
    if env.get("OPENAI_API_KEY"):
        return env["OPENAI_API_KEY"]
    provider, account = (
        env.get("OPENAI_IDENTITY_PROVIDER_ID"),
        env.get("OPENAI_SERVICE_ACCOUNT_ID"),
    )
    if not (
        provider
        and account
        and (env.get("OPENAI_IDENTITY_TOKEN_FILE") or env.get("OPENAI_IDENTITY_TOKEN"))
    ):
        return None
    body = {
        "grant_type": TOKEN_EXCHANGE,
        "subject_token_type": "urn:ietf:params:oauth:token-type:jwt",
        "subject_token": _identity_token(env, "OPENAI"),
        "identity_provider_id": provider,
        "service_account_id": account,
    }
    try:
        return _post_json("https://auth.openai.com/oauth/token", body)["access_token"]
    except (urllib.error.URLError, KeyError, ValueError) as error:
        raise UpdateError(
            f"openai: federation token exchange failed ({error})"
        ) from error


def google_credential(env: dict[str, str]) -> str | None:
    """Path to the ``agy`` CLI on ``PATH``, or None; ``agy`` uses its own signed-in session."""
    return shutil.which("agy", path=env.get("PATH"))


CREDENTIALS = {
    "anthropic": anthropic_credential,
    "openai": openai_credential,
    "google": google_credential,
}


def fetch_anthropic(key: str) -> list[str]:
    headers = {"authorization": f"Bearer {key}", "anthropic-version": "2026-10-21"}
    ids: list[str] = []
    url = f"{ANTHROPIC_API}/v1/models?limit=1000"
    while True:
        page = _get_json(url, headers)
        ids += [model["id"] for model in page["data"]]
        if not page.get("has_more"):
            return ids
        url = f"{ANTHROPIC_API}/v1/models?limit=1000&after_id={page['last_id']}"


def fetch_openai(key: str) -> list[str]:
    page = _get_json(
        "https://api.openai.com/v1/models", {"Authorization": f"Bearer {key}"}
    )
    return [model["id"] for model in page["data"]]


def fetch_google(agy: str) -> list[str]:
    """Base ids from ``agy models``; UpdateError when it fails or lists nothing.

    stdin is closed so a signed-out ``agy`` cannot block on a login prompt.
    """
    try:
        result = subprocess.run(
            [agy, "models"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=120,
            check=True,
        )
    except (OSError, subprocess.SubprocessError) as error:
        stderr = getattr(error, "stderr", None) or ""
        raise UpdateError(
            f"google: `agy models` failed ({error}); sign in with an interactive `agy` run. {stderr.strip()}"
        ) from error
    ids = ids_from_listing(result.stdout)
    if not ids:
        raise UpdateError(
            "google: `agy models` listed no models; sign in with an interactive `agy` run."
        )
    return ids


FETCHERS = {
    "anthropic": fetch_anthropic,
    "openai": fetch_openai,
    "google": fetch_google,
}

EFFORT_SUFFIX = re.compile(r"-(?:low|medium|high|xhigh|max)$")


def ids_from_text(text: str) -> list[str]:
    """Base model ids from ``agy models`` output: the first tab-separated field per row.

    Rows without a tab (the ``Fetching available models...`` banner) are skipped, and a
    trailing effort suffix is dropped, so ``gemini-4-neon-high`` yields ``gemini-4-neon``.
    """
    ids: list[str] = []
    for line in text.splitlines():
        if "\t" not in line:
            continue
        model_id = EFFORT_SUFFIX.sub("", line.split("\t", 1)[0].strip())
        if model_id and model_id not in ids:
            ids.append(model_id)
    return ids


def ids_from_listing(listing: dict | list | str) -> list[str]:
    """Model ids from an API response (``data[].id``), a Codex models cache
    (``models[].slug``), or the plain-text output of ``agy models``."""
    if isinstance(listing, str):
        return ids_from_text(listing)
    if isinstance(listing, dict):
        listing = listing.get("data", listing.get("models", []))
    ids = []
    for entry in listing:
        model_id = (
            entry if isinstance(entry, str) else entry.get("id") or entry.get("slug")
        )
        if model_id:
            ids.append(model_id)
    return ids


# --- selection ----------------------------------------------------------------


def version_of(model_id: str, pattern: str) -> tuple[int, ...] | None:
    compiled = re.compile(pattern)
    if compiled.groups < 1:
        raise UpdateError(
            f"family pattern {pattern!r} must define a capturing group for the version"
        )
    match = compiled.match(model_id)
    if not match:
        return None
    raw = match.group(1)
    if raw is None:
        return (0,)
    return tuple(int(part) for part in re.split(r"[.-]", raw))


def newest(ids: list[str], pattern: str) -> str | None:
    """The id with the highest version that matches ``pattern``, or None."""
    versioned = [(version_of(i, pattern), i) for i in ids]
    versioned = [(v, i) for v, i in versioned if v is not None]
    return max(versioned)[1] if versioned else None


def plan(
    registry: dict, listings: dict[str, list[str]]
) -> tuple[list[dict], list[str], list[str]]:
    """Return (updates, notes, unmatched). An update is {provider, family, old, new};
    ``unmatched`` names families no listed model matches."""
    updates, notes, unmatched = [], [], []
    for provider, spec in registry["providers"].items():
        if provider not in listings:
            continue
        ids = listings[provider]
        for family, entry in spec["families"].items():
            current, pattern = entry["current"], entry["pattern"]
            latest = newest(ids, pattern)
            if latest is None:
                unmatched.append(f"{provider}/{family}")
                notes.append(
                    f"{provider}/{family}: no listed model matches `{pattern}`."
                )
                continue
            if current not in ids:
                notes.append(f"{provider}/{family}: `{current}` is no longer listed.")
            latest_version = version_of(latest, pattern) or ()
            if latest_version > (version_of(current, pattern) or ()):
                updates.append(
                    {
                        "provider": provider,
                        "family": family,
                        "old": current,
                        "new": latest,
                    }
                )
    return updates, notes, unmatched


# --- rewriting ----------------------------------------------------------------


def tracked_files(root: Path, globs: list[str]) -> list[Path]:
    listed = subprocess.run(
        ["git", "ls-files", "-z"], cwd=root, check=True, capture_output=True, text=True
    ).stdout.split("\0")
    return [
        root / name
        for name in listed
        if name and name != REGISTRY and any(fnmatch.fnmatch(name, g) for g in globs)
    ]


def id_regex(model_id: str) -> re.Pattern[str]:
    # Exact id only: not a prefix of a longer id (gpt-6-luna-mini, gpt-6-luna.1), but a
    # sentence-ending period is fine.
    return re.compile(rf"(?<![\w.-]){re.escape(model_id)}(?![\w-]|\.\w)")


def retired_regex(patterns: list[str]) -> re.Pattern[str]:
    """Match any retired id with the same boundaries as ``id_regex``.

    A variant or snapshot of a retired id (``gpt-6-luna-mini``) and a longer current id
    that merely starts with it (``claude-opus-5-5`` for a retired ``claude-opus-5``) do not match.
    """
    return re.compile("|".join(rf"(?<![\w.-])(?:{p})(?![\w-]|\.\w)" for p in patterns))


def rewrite(root: Path, globs: list[str], updates: list[dict]) -> list[Path]:
    changed = []
    for path in tracked_files(root, globs):
        text = path.read_text()
        new = text
        for update in updates:
            new = id_regex(update["old"]).sub(update["new"], new)
        if new != text:
            path.write_text(new)
            changed.append(path)
    return changed


# --- generated docs -----------------------------------------------------------


def regenerate_reference(root: Path) -> list[Path]:
    """Rewrite ``docs/reference/`` when the repository publishes generated pages.

    The pages print plugin versions and agent model ids, so a bump without a
    regeneration fails ``gen_docs_reference.py --check`` in ``scripts/validate``.
    """
    generator = root / "scripts" / "gen_docs_reference.py"
    if not generator.is_file() or not (root / "docs" / "reference").is_dir():
        return []
    spec = importlib.util.spec_from_file_location("_gen_docs_reference", generator)
    if spec is None or spec.loader is None:
        raise UpdateError(f"cannot load {generator}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses look the module up while loading
    try:
        spec.loader.exec_module(module)
    except ModuleNotFoundError as exc:
        raise UpdateError(
            f"regenerating docs/reference needs {exc.name}; run with `uv run --with pyyaml`"
        ) from exc
    finally:
        sys.modules.pop(spec.name, None)
    try:
        return module.write_pages(root)
    except module.ReferenceDataError as exc:
        raise UpdateError(f"cannot regenerate docs/reference: {exc}") from exc


# --- versions -----------------------------------------------------------------


def bump_patch(version: str) -> str:
    major, minor, patch = (int(p) for p in version.split("."))
    return f"{major}.{minor}.{patch + 1}"


def replace_once(path: Path, old: str, new: str) -> None:
    text = path.read_text()
    if text.count(old) != 1:
        raise UpdateError(
            f"{path}: expected exactly one {old!r}, found {text.count(old)}"
        )
    path.write_text(text.replace(old, new))


def bump_versions(root: Path, changed: list[Path]) -> dict[str, tuple[str, str]]:
    """Patch-bump every plugin with a non-test change, then the marketplace once."""
    plugins = sorted(
        {
            p.relative_to(root).parts[1]
            for p in changed
            if p.relative_to(root).parts[0] == "plugins"
            and "tests" not in p.relative_to(root).parts[2:3]
        }
    )
    bumps: dict[str, tuple[str, str]] = {}
    for name in plugins:
        base = root / "plugins" / name
        old = json.loads((base / ".claude-plugin/plugin.json").read_text())["version"]
        new = bump_patch(old)
        bumps[name] = (old, new)
        for manifest in PLUGIN_MANIFESTS:
            if (base / manifest).exists():
                replace_once(
                    base / manifest, f'"version": "{old}"', f'"version": "{new}"'
                )
        for marketplace in MARKETPLACES:
            path = root / marketplace
            text = path.read_text()
            entry = re.compile(
                rf'("name": "{re.escape(name)}"[^}}]*?"version": "){re.escape(old)}"',
                re.DOTALL,
            )
            text, count = entry.subn(rf'\g<1>{new}"', text)
            if count != 1:
                raise UpdateError(
                    f"{marketplace}: plugin entry {name} at {old} not found"
                )
            path.write_text(text)
        for doc, patterns in (
            ("AGENTS.md", [f"**{name}** (v{{}})"]),
            ("README.md", [f"| **{name}** | {{}} |", f"**{name}** (v{{}})"]),
        ):
            path = root / doc
            if path.exists():
                text = path.read_text()
                hits = sum(text.count(pattern.format(old)) for pattern in patterns)
                if hits == 0 and f"**{name}**" in text:
                    raise UpdateError(
                        f"{doc}: lists {name} but no version text matches {old}; update the patterns in bump_versions"
                    )
                for pattern in patterns:
                    text = text.replace(pattern.format(old), pattern.format(new))
                path.write_text(text)

    if bumps or changed:
        old = json.loads((root / MARKETPLACES[0]).read_text())["version"]
        new = bump_patch(old)
        bumps["marketplace"] = (old, new)
        for marketplace in MARKETPLACES:
            path = root / marketplace
            text = path.read_text()
            head, sep, tail = text.partition('"plugins"')
            target = f'"version": "{old}"'
            if head.count(target) != 1:
                raise UpdateError(
                    f"{marketplace}: expected one top-level {target}, found {head.count(target)}"
                )
            path.write_text(head.replace(target, f'"version": "{new}"') + sep + tail)
        citation = root / "CITATION.cff"
        if citation.exists():
            text = re.sub(
                r"^version: .*$",
                f"version: {new}",
                citation.read_text(),
                flags=re.MULTILINE,
            )
            text = re.sub(
                r"^date-released: .*$",
                f'date-released: "{dt.date.today().isoformat()}"',
                text,
                flags=re.MULTILINE,
            )
            citation.write_text(text)
    return bumps


# --- driver -------------------------------------------------------------------


# Providers whose saved listing may be the plain text of their CLI rather than JSON.
TEXT_LISTINGS = {"google"}


def read_listing(provider: str, path: Path) -> dict | list | str:
    """A saved listing: JSON, or for a TEXT_LISTINGS provider the plain text of ``agy models``."""
    try:
        text = path.expanduser().read_text()
    except OSError as error:
        raise UpdateError(
            f"{provider}: cannot read --from-file {path}: {error}"
        ) from error
    try:
        return json.loads(text)
    except json.JSONDecodeError as error:
        if provider in TEXT_LISTINGS:
            return text
        raise UpdateError(
            f"{provider}: --from-file {path} is not valid JSON ({error})"
        ) from error


def collect_listings(
    registry: dict, from_files: list[str]
) -> tuple[dict[str, list[str]], list[str], list[str]]:
    """Return (listings, warnings, skipped).

    ``warnings`` name required providers that were skipped and make the check
    incomplete; ``skipped`` names optional providers that were skipped and do not.
    """
    listings, warnings, skipped = {}, [], []
    for item in from_files:
        provider, _, path = item.partition("=")
        if provider not in registry["providers"] or not path:
            raise UpdateError(
                f"--from-file expects PROVIDER=PATH with PROVIDER in {sorted(registry['providers'])}"
            )
        listings[provider] = ids_from_listing(read_listing(provider, Path(path)))
    for provider, spec in registry["providers"].items():
        if provider in listings:
            continue
        key = CREDENTIALS[provider](dict(os.environ))
        if not key:
            message = f"{provider}: no credential ({spec['credentials']}); skipped."
            (skipped if spec.get("optional") else warnings).append(message)
            continue
        try:
            listings[provider] = FETCHERS[provider](key)
        except UpdateError as error:
            if not spec.get("optional"):
                raise
            skipped.append(f"{error} Skipped.")
        except (urllib.error.URLError, KeyError, ValueError) as error:
            raise UpdateError(
                f"{provider}: model list request failed: {error}"
            ) from error
    if not listings:
        raise UpdateError(
            "no provider list available: set ANTHROPIC_API_KEY and/or OPENAI_API_KEY, put a signed-in agy on PATH, or pass --from-file"
        )
    return listings, warnings, skipped


def summarize(updates, notes, warnings, bumps, changed, root, checked) -> str:
    lines = [f"Checked: {', '.join(sorted(checked))}.", ""]
    if updates:
        lines += ["| Provider | Family | Old | New |", "|---|---|---|---|"]
        lines += [
            f"| {u['provider']} | {u['family']} | `{u['old']}` | `{u['new']}` |"
            for u in updates
        ]
        lines.append("")
    else:
        lines += ["Every family is on its newest listed id.", ""]
    if changed:
        lines += [
            f"Rewrote {len(changed)} file(s): "
            + ", ".join(f"`{p.relative_to(root)}`" for p in changed),
            "",
        ]
    if bumps:
        lines += [
            "Version bumps: "
            + ", ".join(f"{k} {a} -> {b}" for k, (a, b) in bumps.items()),
            "",
        ]
    for note in notes + warnings:
        lines.append(f"- {note}")
    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument(
        "--apply",
        action="store_true",
        help="rewrite ids, update the registry, and bump versions",
    )
    parser.add_argument(
        "--summary", type=Path, help="write a Markdown summary to this path"
    )
    parser.add_argument(
        "--from-file", action="append", default=[], metavar="PROVIDER=PATH"
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="fail when a required provider is skipped or a family matches no listed model",
    )
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args(argv)

    root = args.root.resolve()
    registry_path = root / REGISTRY
    registry = json.loads(registry_path.read_text())
    try:
        listings, warnings, skipped = collect_listings(registry, args.from_file)
        updates, notes, unmatched = plan(registry, listings)
        changed, bumps = [], {}
        if args.apply and updates:
            changed = rewrite(root, registry["scan"], updates)
            for update in updates:
                registry["providers"][update["provider"]]["families"][update["family"]][
                    "current"
                ] = update["new"]
                registry["retired"].append(re.escape(update["old"]))
            registry_path.write_text(json.dumps(registry, indent=2) + "\n")
            bumps = bump_versions(root, changed)
            changed += [p for p in regenerate_reference(root) if p not in changed]
    except UpdateError as error:
        print(f"::error::{error}", file=sys.stderr)
        return 1

    for warning in warnings:
        print(f"::warning::{warning}", file=sys.stderr)
    summary = summarize(
        updates, notes + skipped, warnings, bumps, changed, root, listings
    )
    print(summary)
    if args.summary:
        args.summary.write_text(summary)
    incomplete = bool(warnings or unmatched)
    if output := os.environ.get("GITHUB_OUTPUT"):
        with open(output, "a") as handle:
            handle.write(f"changed={'true' if args.apply and updates else 'false'}\n")
            handle.write(f"incomplete={'true' if incomplete else 'false'}\n")
    if args.strict and incomplete:
        print(
            "::error::incomplete check: "
            + "; ".join(
                warnings + [f"{f}: no listed model matches" for f in unmatched]
            ),
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
