# HED engine API, version 1

The public HED engine is served at `https://hedtools.org/hed-lsp/v1`.
It answers JSON over HTTPS, needs no key, and limits each client by rate.
Every response carries `apiVersion` (`1.0`).
POST bodies must be JSON with `Content-Type: application/json`.

## `GET /v1/health`

```bash
curl -sS https://hedtools.org/hed-lsp/v1/health
```

```json
{"apiVersion":"1.0","status":"ok","version":"0.4.0","commit":"a449a75","schemas":{"default":"8.5.0","degraded":[]},"semantic":{"state":"disabled","failures":0,"index":"8.5.0,sc:score_2.1.0,la:lang_1.1.0"},"uptimeSeconds":5772}
```

- `status`: `ok`; `degraded` (still 200) when a schema failed or runs on a fallback,
  listed in `schemas.degraded`; `starting` (503, `Retry-After: 1`) while the default schema loads.
- `semantic.state`: whether meaning-based tag search is available (`disabled`, `loading`, `ready`, `unavailable`).

## `GET /v1/schemas`

```bash
curl -sS https://hedtools.org/hed-lsp/v1/schemas
```

```json
{"apiVersion":"1.0","default":"8.5.0","schemas":[
 {"spec":"8.5.0","status":"loaded","used":"8.5.0"},
 {"spec":"8.5.0,sc:score_2.2.0,la:lang_1.2.0,mo:mouse_1.0.0","status":"loaded","used":"8.5.0,sc:score_2.2.0,la:lang_1.2.0,mo:mouse_1.0.0"},
 {"spec":"8.5.0,la:lang_1.2.0","status":"loaded","used":"8.5.0,la:lang_1.2.0"},
 {"spec":"8.5.0,sc:score_2.2.0","status":"loaded","used":"8.5.0,sc:score_2.2.0"},
 {"spec":"8.4.0","status":"loaded","used":"8.4.0"},
 {"spec":"8.3.0","status":"loaded","used":"8.3.0"}]}
```

This was the list on 2026-12-05; it changes as schemas are released,
so read it rather than copying a `spec` from here.

- Only the listed specs are served.
  A request without `schema` uses `default`, the standard schema alone,
  which rejects library tags such as `sc:Photic-driving`.
- `schema` is a string or an array of strings.
  Its parts are split on commas and compared as a set,
  so the order of the parts does not matter.
- `used` differs from `spec` when the engine fell back to a bundled copy.
  A schema that failed to load has `retryAfterSeconds`.

## `POST /v1/validate`

Body: `strings`, an array of at most 100 strings of at most 4096 characters each;
`schema`, optional.

```bash
curl -sS -X POST https://hedtools.org/hed-lsp/v1/validate \
  -H 'Content-Type: application/json' \
  -d '{"strings": ["Sensory-event, sc:Photic-driving"], "schema": "8.5.0,sc:score_2.2.0"}'
```

```json
{"apiVersion":"1.0","schema":{"requested":"8.5.0,sc:score_2.2.0","used":"8.5.0,sc:score_2.2.0"},"results":[{"index":0,"valid":true,"issues":[],"issueCount":0,"truncated":false}]}
```

The same string without `schema` fails:

```bash
curl -sS -X POST https://hedtools.org/hed-lsp/v1/validate \
  -H 'Content-Type: application/json' \
  -d '{"strings": ["Sensory-event, sc:Photic-driving"]}'
```

```json
{"apiVersion":"1.0","schema":{"requested":"8.5.0","used":"8.5.0"},"results":[{"index":0,"valid":false,"issues":[{"code":"TAG_NAMESPACE_PREFIX_INVALID","level":"error","message":"ERROR: [TAG_NAMESPACE_PREFIX_INVALID] Tag \"Photic-driving\" is declared to use a library schema nicknamed \"sc\" in the dataset's schema listing, but no such schema was found. ..."}],"issueCount":1,"truncated":false}]}
```

- `valid` is true when no issue has level `error`; warnings alone leave a string valid.
- Each issue has `code`, `level`, `message`, and, when it points at part of the string,
  `bounds`, the start and end character offsets.
- `issueCount` counts every issue; `truncated` is true when issues were left out
  (more than 100 for one string) or a message was cut.
- An item that is not a string, or is longer than 4096 characters,
  gets `{"index": i, "error": {"code": "INVALID_STRING", ...}}` and the others are still checked.

String validation checks tags and syntax against the schema only.
`Def/Name` passes without a matching `Definition/Name`,
and a placeholder such as `Label/#` passes without the value that replaces it.

## `POST /v1/suggest`

Body: `queries`, an array of at most 50 non-blank strings of at most 512 characters
(at most 20 when `semantic` is true);
`top`, an integer from 1 to 50 (default 10);
`schema`, optional;
`semantic`, a boolean (default false).

```bash
curl -sS -X POST https://hedtools.org/hed-lsp/v1/suggest \
  -H 'Content-Type: application/json' \
  -d '{"queries": ["photic"], "top": 5, "schema": "8.5.0,sc:score_2.2.0"}'
```

```json
{"apiVersion":"1.0","schema":{"requested":"8.5.0,sc:score_2.2.0","used":"8.5.0,sc:score_2.2.0"},"results":[{"index":0,"query":"photic","suggestions":[{"tag":"sc:Photic-driving"},{"tag":"sc:Intermittent-photic-stimulation"},{"tag":"sc:Intermittent-photic-stimulation-#"},{"tag":"sc:Intermittent-photic-stimulation-effect"}]}]}
```

Suggestions are candidates, not validated results.
A tag ending in `-#` is not valid as written:
`sc:Intermittent-photic-stimulation-#` fails `PLACEHOLDER_INVALID`,
and it needs a value as `<term>/<value>`, such as `sc:Intermittent-photic-stimulation/5`
(hed-standard/hed-lsp#88 tracks the engine side).
Some candidates, such as `Button`, are not valid alone either,
so validate every string assembled from them.
Suggestions match by tag name, so search with the words a tag would use.
With `semantic: true`, the answer carries `semantic.status`;
anything other than `ok` means only name matching ran.

## Errors

Request errors have the shape
`{"apiVersion":"1.0","error":{"code":...,"message":...,"details":...},"requestId":...}`.

| Status | Code | What to do |
|---|---|---|
| 400 | `UNKNOWN_SCHEMA` | Choose a spec from `error.details.allowed` |
| 400 | `BATCH_TOO_LARGE` | Split into requests of at most 100 strings or 50 queries |
| 400 | `INVALID_JSON`, `INVALID_REQUEST`, `UNKNOWN_FIELD` | Fix the body; only the fields above are accepted |
| 413 | `PAYLOAD_TOO_LARGE` | The body is over 512 KiB; split it |
| 429 | `RATE_LIMITED` | Wait `Retry-After` seconds, retry once (over 60 s: report to the user) |
| 503 | `STARTING`, `OVERLOADED`, `SEMANTIC_BUSY`, `SCHEMA_UNAVAILABLE`, `TIMEOUT` | Wait `Retry-After` seconds, retry once (over 60 s: report to the user) |

An unknown spec, for example:

```bash
curl -sS -X POST https://hedtools.org/hed-lsp/v1/validate \
  -H 'Content-Type: application/json' \
  -d '{"strings": ["Red"], "schema": "8.2.0"}'
```

```json
{"apiVersion":"1.0","error":{"code":"UNKNOWN_SCHEMA","message":"schema is not one of the allowed schemas","details":{"allowed":["8.5.0","8.5.0,sc:score_2.2.0,la:lang_1.2.0,mo:mouse_1.0.0","8.5.0,la:lang_1.2.0","8.5.0,sc:score_2.2.0","8.4.0","8.3.0"]}},"requestId":"..."}
```

To see the status code and `Retry-After` header of a response, add `-i` (or `-D -`) to `curl`.
When `Retry-After` is more than 60 seconds (`SCHEMA_UNAVAILABLE` backs off up to 10 minutes),
report it to the user instead of waiting.

## Rate

At the engine's published defaults, each client address has a budget
that refills at about 100 ordinary strings or queries per second, with bursts up to 1000;
a string costs one unit per 256 characters.
Sequential batches of 100 stay well inside it.
Run requests one after another rather than in parallel:
more than 4 at once from one client get 503 `OVERLOADED`.
