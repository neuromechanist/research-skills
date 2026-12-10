---
name: hed-annotation
description: "Use this skill for \"validate HED\", \"check HED string\", \"HED annotation\", \"HED tags\", \"Hierarchical Event Descriptors\", \"find a HED tag\", \"which HED tag\", \"annotate events with HED\", \"HED column\", \"SCORE library tags\", \"HED library schema\", \"fix HED errors\", or when the user wants to write, check, or correct HED strings for events, using the public HED engine over HTTPS with nothing to install."
version: 0.1.0
metadata:
  summary: "Writes, validates, and corrects Hierarchical Event Descriptors (HED) strings for events through the public HED engine on the web, with nothing to install. It finds schema tags, including tags from library schemas, and confirms fixes for reported validation errors."
---

# HED Annotation

Write, validate, and correct Hierarchical Event Descriptors (HED) strings
with the public HED engine at `https://hedtools.org/hed-lsp/v1`.
Nothing is installed: every step is one `curl` call over HTTPS.
The engine is the same one behind the hed-lsp language server,
and it serves the standard schema and the SCORE, LANG, and MOUSE library schemas.

The full request and response reference, with limits and error codes,
is in `references/hed-api.md`.

## When to Use

- Checking that a HED string, or a `HED` column of an `events.tsv` file, is valid
- Finding the right schema tag for an event ("button press", "eye blink", "photic stimulation")
- Fixing the errors a validator reported, and confirming the fix
- Annotating with library tags such as SCORE (`sc:`) for clinical EEG

## Rules

- Never invent tags.
  Every tag you report appeared in a string that `/v1/validate` accepted under the named spec.
  A suggestion is never a result until it is validated:
  `/v1/suggest` can return tags that are not valid alone,
  and a tag ending in `-#` is not valid as written (it needs a value).
  A string is only called valid after the engine said `"valid": true` for it under the schema you name.
- HED strings and queries are sent to `hedtools.org`.
  Per the engine's documentation (hed-lsp `docs/daemon.md`, "What is logged and kept"),
  the engine does not log request bodies, queries, HED strings, or IP addresses;
  that covers the engine, not the Apache web server in front of it, which keeps its own logs.
  Ask the user before sending anything identifying or confidential
  (for example free text in `Description/` values), and offer the local options below instead.
- Never hard-code a schema version.
  Read `/v1/schemas` each session and choose from what it lists.
- If the engine cannot be reached, stop and tell the user.
  A sandbox, a firewall, or a proxy that blocks `hedtools.org` means the tags cannot be checked;
  do not fall back to guessing tags from memory.

## Workflow

### 1. Check that the engine is reachable

```bash
curl -sS --max-time 20 https://hedtools.org/hed-lsp/v1/health
```

A reachable engine answers with JSON whose `status` is `ok`
(`degraded` is still usable; `schemas.degraded` names the schemas that are not).
A 503 with `"status": "starting"` and `Retry-After: 1` means the engine is still loading:
wait a second and retry once; that is not a blocked network.
If `curl` fails to connect, times out, or gets a page that is not this JSON
(for example a proxy's HTML block page),
stop and tell the user that the network to `hedtools.org` is blocked in this environment,
and point them to the local options below.

### 2. Choose the schema

```bash
curl -sS --max-time 20 https://hedtools.org/hed-lsp/v1/schemas
```

The answer lists `default` and every served `spec`, such as the standard schema alone
or the standard schema with library schemas (`sc:` SCORE, `la:` LANG, `mo:` MOUSE).

- With only standard tags, omit `schema`; the engine uses `default`.
- With library tags, pass the `spec` that names every library prefix the strings use.
  A bare request rejects `sc:` tags with `TAG_NAMESPACE_PREFIX_INVALID`.
- If the dataset's `dataset_description.json` has a `HEDVersion`,
  pick the `spec` that matches it, and tell the user when no listed `spec` does.
- Pass the chosen `spec` exactly as listed, in both `/v1/validate` and `/v1/suggest`.

### 3. Look up tags

`POST /v1/suggest` takes at most 50 queries per request and returns candidate tags for each.

```bash
curl -sS --max-time 30 -X POST https://hedtools.org/hed-lsp/v1/suggest \
  -H 'Content-Type: application/json' \
  -d '{"queries": ["button press", "eye blink"], "top": 5}'
```

Each result has `query` and `suggestions`, a list of `{"tag": ...}` candidate objects
(for "button press" the candidates are `Button`, `Response-button`, `Mouse-button`, `Press`, `Push`).
Candidates are not results: `Button` and `Response-button` alone fail `TAG_INVALID`,
while `Agent-action, Participant-response, (Press, Mouse-button)` validates.
Add `"schema"` with a library `spec` to search library tags as well;
"photic" finds nothing in the standard schema and `sc:Photic-driving` with SCORE.
A candidate ending in `-#`, such as `sc:Intermittent-photic-stimulation-#`,
fails `PLACEHOLDER_INVALID` as written; write it as `<term>/<value>`
(`sc:Intermittent-photic-stimulation/5` validates; hed-standard/hed-lsp#88 tracks the engine side).
Assemble the string from candidates, then validate it.

### 4. Validate

`POST /v1/validate` takes at most 100 strings per request; split longer lists into batches.

```bash
curl -sS --max-time 30 -X POST https://hedtools.org/hed-lsp/v1/validate \
  -H 'Content-Type: application/json' \
  -d '{"strings": ["Sensory-event, Visual-presentation, (Image, Face)", "Agent-action, (Press, Key/Left)"]}'
```

Each result has `index`, `valid`, and `issues`;
each issue has `code` (such as `TAG_INVALID`), `level` (`error` or `warning`),
`message`, and usually `bounds`, the character range in the string.
Here the first string is valid and the second fails with `TAG_INVALID` on `Key/Left`.
A string with only warnings is valid.

For many strings, or strings with quotes, write the JSON body to a file
and send it with `--data @body.json` instead of quoting it on the command line.

Fix each error from its `code` and `bounds`, look up replacements with step 3,
and validate again until every string is valid.
Report the final strings, the `spec` used (`schema.used` in the answer), and that the engine accepted them.

### 5. Errors and limits

- **429 or 503:** the `-sS` commands above do not show headers,
  so repeat the request with `curl -i` (or `-D -`) to read the `Retry-After` header.
  Wait that many seconds and retry once.
  If `Retry-After` is more than 60 seconds (`SCHEMA_UNAVAILABLE` backs off up to 10 minutes),
  report it to the user instead of waiting.
  If the retry fails too, stop and report the status and `error.code` to the user.
- **400 `UNKNOWN_SCHEMA`:** the `spec` is not served;
  choose from `error.details.allowed` and say which one you used.
- **400 `BATCH_TOO_LARGE`:** more than 100 strings or 50 queries; split the request.
- An item that is not a string, or a string over 4096 characters,
  gets an item `error` (`INVALID_STRING`) while the other items are still checked.

## What string validation does not check

Validating strings one at a time checks each tag and its syntax against the schema,
and nothing that needs the rest of the dataset:

- **Definitions:** `Def/Name` is accepted whether or not a `Definition/Name` exists anywhere.
- **Sidecar placeholders:** a `#` in a string such as `Label/#` is accepted as written;
  the value that replaces it from an `events.tsv` column is not checked.

Say so when you report a result, and recommend a full dataset validation
(the HED or BIDS validator) before a dataset is shared.

## Local options

When the network is blocked, or for whole sidecars and `events.tsv` files with definitions:

- The hed-lsp language server (`https://github.com/hed-standard/hed-lsp`)
  runs the same engine in an editor; a later `hed-engine` plugin will package it.
- VisLab's HED-MCP (`https://github.com/hed-standard/hed-mcp`)
  validates strings, sidecars with definitions, and TSV files locally.

Both need Node.js and a local build, so offer them to the user rather than installing them.
