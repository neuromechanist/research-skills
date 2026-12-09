#!/bin/sh
# Antigravity (agy) PreToolUse hook: deny npm, npx, pip, and uv pip install.
#
# Opt-in template. Copy hooks.json to <repo>/.agents/hooks.json and this file to
# <repo>/.agents/hooks/deny-package-managers.sh. agy runs hook commands from the
# directory that holds hooks.json, so the relative path in hooks.json resolves.
#
# This is a best-effort guardrail against accidental use, not a security
# boundary: an agent that sets out to evade it can (an alias, a function, a
# script file, eval, or a variable holding the command name all pass).
#
# agy fails open when a user or workspace hook errors (non-zero exit, timeout,
# missing file, invalid JSON), so this script always exits 0 and blocks only by
# printing {"decision": "deny"}. Anything else prints {"decision": "allow"},
# which hands the call to the next hook or the normal permission policy.
#
# Input: the PreToolUse payload on stdin, compact JSON on one line.
# toolCall.args.CommandLine holds the shell command, still JSON-escaped:
# agy sends `&` as & and a newline as \n (verified on agy 1.5.27), so the
# value is decoded before matching. Each simple command is checked at command
# position, after wrapper words (sudo, env, command, exec, time, nohup, xargs,
# nice, builtin, variable assignments, and `bash -c` style shells).

payload=$(cat | tr '\n' ' ')
escaped=$(printf '%s' "$payload" |
    sed -nE 's/.*"CommandLine"[[:space:]]*:[[:space:]]*"(([^"\\]|\\.)*)".*/\1/p')

# Decode JSON escapes: \\ is parked on a control byte so it cannot combine with
# the next character; control escapes become command separators.
park=$(printf '\001')
command_line=$(printf '%s\n' "$escaped" | sed \
    -e "s/\\\\\\\\/$park/g" \
    -e 's/\\[nrt]/;/g' \
    -e 's/\\u0026/\&/g' \
    -e 's/\\u003[cC]/</g' \
    -e 's/\\u003[eE]/>/g' \
    -e 's/\\"/"/g' \
    -e "s/$park/\\\\/g")

verdict=$(printf '%s\n' "$command_line" | awk '
function strip_quotes(word) {
    gsub(/^["'\'']+|["'\'']+$/, "", word)
    return word
}
# Split into simple commands: separators outside quotes become ";", separators
# inside quotes become spaces, and the quoted argument of `bash -c` style
# shells is opened up so its commands are checked too.
function normalize(s,    out, k, c, q, tq, seg) {
    out = ""; q = ""; tq = ""
    for (k = 1; k <= length(s); k++) {
        c = substr(s, k, 1)
        if (q != "") {
            if (c == q) { q = ""; out = out c; continue }
            if (q == "\"" && c == "\\") { out = out c substr(s, k + 1, 1); k++; continue }
            if (c ~ /[;&|()`{}]/) c = " "
            out = out c
            continue
        }
        if (tq != "" && c == tq) { tq = ""; out = out ";"; continue }
        if (c == "\"" || c == "'\''") {
            seg = out
            sub(/.*;/, "", seg)
            if (tq == "" && seg ~ /(^|[[:space:]\/])(bash|sh|zsh|dash|ksh)[[:space:]]+(-[A-Za-z]+[[:space:]]+)*-[A-Za-z]*c[A-Za-z]*[[:space:]]*$/) {
                tq = c
                out = out ";"
                continue
            }
            q = c
            out = out c
            continue
        }
        if (c == "$" && substr(s, k + 1, 1) == "(") { out = out ";"; k++; continue }
        if (c ~ /[;&|()`{}]/) c = ";"
        out = out c
    }
    return out
}
{
    count = split(normalize($0), segments, /;/)
    for (s = 1; s <= count; s++) {
        n = split(segments[s], words, /[[:space:]]+/)
        i = 1
        while (i <= n && words[i] == "") i++
        # Skip wrapper words, their options, and variable assignments.
        while (i <= n) {
            word = strip_quotes(words[i])
            base = word
            sub(/.*\//, "", base)
            if (word ~ /^[A-Za-z_][A-Za-z0-9_]*=/) { i++; continue }
            if (base ~ /^(sudo|env|command|exec|time|nohup|xargs|nice|builtin)$/) {
                i++
                while (i <= n && (words[i] ~ /^-/ || words[i] ~ /^[0-9]+$/)) i++
                continue
            }
            if (base ~ /^(bash|sh|zsh|dash|ksh)$/ && i < n && words[i + 1] ~ /^-[A-Za-z]*c[A-Za-z]*$/) {
                i += 2
                continue
            }
            break
        }
        if (i > n) continue
        word = strip_quotes(words[i])
        sub(/.*\//, "", word)
        next_word = strip_quotes(words[i + 1])
        third_word = strip_quotes(words[i + 2])
        if (word ~ /^(npm|npx)$/ || word ~ /^pip[0-9.]*$/) { print "deny"; exit }
        if (word ~ /^python[0-9.]*$/ && next_word == "-m" && third_word ~ /^pip[0-9.]*$/) { print "deny"; exit }
        if (word == "uv" && next_word == "pip" && third_word == "install") { print "deny"; exit }
    }
    print "allow"
}')

if [ "$verdict" = "deny" ]; then
    printf '%s\n' '{"decision": "deny", "reason": "This project bans npm, npx, and pip. Use bun or bunx for JavaScript and uv (uv add, uv run, uv tool install) for Python."}'
else
    printf '%s\n' '{"decision": "allow"}'
fi
exit 0
