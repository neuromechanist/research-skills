#!/bin/sh
# Antigravity (agy) PreToolUse hook: deny npm, npx, and pip commands.
#
# Opt-in template. Copy hooks.json to <repo>/.agents/hooks.json and this file to
# <repo>/.agents/hooks/deny-package-managers.sh. agy runs hook commands from the
# directory that holds hooks.json, so the relative path in hooks.json resolves.
#
# agy fails open when a user or workspace hook errors (non-zero exit, timeout,
# missing file, invalid JSON), so this script always exits 0 and blocks only by
# printing {"decision": "deny"}. Anything else prints {"decision": "allow"},
# which hands the call to the next hook or the normal permission policy.
#
# Input: the PreToolUse payload on stdin; toolCall.args.CommandLine holds the
# shell command. `uv pip`, `bun`, and `bunx` are not matched.

payload=$(cat | tr '\n' ' ')
command_line=$(printf '%s' "$payload" |
    sed -nE 's/.*"CommandLine"[[:space:]]*:[[:space:]]*"(([^"\\]|\\.)*)".*/\1/p')

# A package-manager word at a command position: line start, or after ; & | ( or
# $( , optionally behind sudo, env assignments, or an absolute path.
pattern='(^|[;&|(]|\$\()[[:space:]]*(sudo[[:space:]]+)?([A-Za-z_][A-Za-z0-9_]*=[^[:space:]]*[[:space:]]+)*([^[:space:];&|()]*/)?(npm|npx|pip|pip3)([[:space:]]|$)'
python_pip='(^|[;&|(]|\$\()[[:space:]]*([^[:space:];&|()]*/)?python[0-9.]*[[:space:]]+-m[[:space:]]+pip([[:space:]]|$)'

if printf '%s\n' "$command_line" | grep -Eq "$pattern|$python_pip"; then
    printf '%s\n' '{"decision": "deny", "reason": "This project bans npm, npx, and pip. Use bun or bunx for JavaScript and uv (uv add, uv run, uv tool install) for Python."}'
else
    printf '%s\n' '{"decision": "allow"}'
fi
exit 0
