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
# The scan is linear in the command length, so large commands finish well
# inside the hook timeout.
#
# Input: the PreToolUse payload on stdin, compact JSON on one line.
# toolCall.args.CommandLine holds the shell command, still JSON-escaped:
# agy sends `&` as the six characters backslash-u-0-0-2-6 and a newline as
# backslash-n (verified on agy 1.5.27), so awk decodes the value first. Each
# simple command is then checked at command position, after shell keywords
# (if, then, do, else, elif, while, until, !) and wrapper words (sudo, env,
# command, exec, time, nohup, xargs, nice, builtin, variable assignments, and
# `bash -c` style shells). `command -v` and `command -V` are lookups and pass.
# Here-document bodies are skipped, not checked as commands.

payload=$(cat | tr '\n' ' ')
escaped=$(printf '%s' "$payload" |
    sed -nE 's/.*"CommandLine"[[:space:]]*:[[:space:]]*"(([^"\\]|\\.)*)".*/\1/p')

verdict=$(printf '%s\n' "$escaped" | awk '
function base_of(w) {
    sub(/.*\//, "", w)
    return w
}
function add(ch) {
    inword = 1
    if (cwlen < 256) { cw = cw ch; cwlen++ }
}
function finish_word() {
    if (inword) { nw++; W[nw] = cw }
    cw = ""; cwlen = 0; inword = 0
}
# Check one simple command (words W[1..nw]) and reset it; 1 means deny.
function check_segment(    i, w, b, nx, th, hit) {
    finish_word()
    hit = 0
    i = 1
    while (i <= nw) {
        w = W[i]; b = base_of(w)
        if (w ~ /^[A-Za-z_][A-Za-z0-9_]*=/) { i++; continue }
        if (w ~ /^(if|then|do|else|elif|while|until|!)$/) { i++; continue }
        if (b == "command" && W[i + 1] ~ /^-[vV]$/) { i = nw + 1; break }
        if (b ~ /^(sudo|env|command|exec|time|nohup|xargs|nice|builtin)$/) {
            i++
            while (i <= nw && (W[i] ~ /^-/ || W[i] ~ /^[0-9]+$/)) i++
            continue
        }
        if (b ~ /^(bash|sh|zsh|dash|ksh)$/ && W[i + 1] ~ /^-[A-Za-z]*c[A-Za-z]*$/) { i += 2; continue }
        break
    }
    if (i <= nw) {
        b = base_of(W[i]); nx = W[i + 1]; th = W[i + 2]
        if (b ~ /^(npm|npx)$/ || b ~ /^pip[0-9.]*$/) hit = 1
        else if (b ~ /^python[0-9.]*$/ && nx == "-m" && th ~ /^pip[0-9.]*$/) hit = 1
        else if (b == "uv" && nx == "pip" && th == "install") hit = 1
    }
    split("", W)
    nw = 0
    return hit
}
# Skip a here-document body that starts after index k; return the index of the
# newline that ends the terminator line (or m). Lines are compared with leading
# tabs removed, and a line longer than the delimiter is never built in full.
function skip_heredoc(k, delim,    j, line, len, dlen, lead, c) {
    dlen = length(delim)
    j = k + 1
    while (j <= m) {
        line = ""; len = 0; lead = 1
        while (j <= m && D[j] != "\n") {
            c = D[j]
            if (lead && c == "\t") { j++; continue }
            lead = 0
            if (len <= dlen) { line = line c; len++ }
            j++
        }
        if (line == delim) return j
        j++
    }
    return m
}
function deny() { print "deny"; exit }
{
    # Decode the JSON string escapes into the character array D[1..m].
    n = split($0, E, "")
    m = 0
    for (k = 1; k <= n; k++) {
        c = E[k]
        if (c == "\\" && k < n) {
            d = E[k + 1]
            if (d == "n") { D[++m] = "\n"; k++; continue }
            if (d == "t") { D[++m] = "\t"; k++; continue }
            if (d == "r") { D[++m] = ";"; k++; continue }
            if (d == "u" && k + 5 <= n) {
                hex = tolower(E[k + 2] E[k + 3] E[k + 4] E[k + 5])
                if (hex == "0026") D[++m] = "&"
                else if (hex == "003c") D[++m] = "<"
                else if (hex == "003e") D[++m] = ">"
                else if (hex == "0027") D[++m] = "\047"
                else D[++m] = "?"
                k += 5
                continue
            }
            D[++m] = d; k++
            continue
        }
        D[++m] = c
    }

    # Tokenize: separators outside quotes end a simple command; the quoted
    # argument of `bash -c` style shells is opened up and checked as commands.
    q = ""; tq = ""; hd = ""; nw = 0; cw = ""; cwlen = 0; inword = 0
    for (k = 1; k <= m; k++) {
        c = D[k]
        if (q != "") {
            if (c == q) { q = ""; continue }
            if (q == "\"" && c == "\\" && k < m) { add(D[k + 1]); k++; continue }
            add(c)
            continue
        }
        if (tq != "" && c == tq) { if (check_segment()) deny(); tq = ""; continue }
        if (c == "\"" || c == "\047") {
            if (tq == "" && !inword && nw >= 2 && base_of(W[nw - 1]) ~ /^(bash|sh|zsh|dash|ksh)$/ && W[nw] ~ /^-[A-Za-z]*c[A-Za-z]*$/) {
                if (check_segment()) deny()
                tq = c
                continue
            }
            q = c; inword = 1
            continue
        }
        if (c == "\\" && k < m) { add(D[k + 1]); k++; continue }
        if (c == "<" && D[k + 1] == "<") {
            finish_word()
            if (D[k + 2] == "<") { k += 2; continue }
            j = k + 2
            if (D[j] == "-") j++
            while (D[j] == " " || D[j] == "\t") j++
            delim = ""
            if (D[j] == "\047" || D[j] == "\"") {
                qq = D[j]; j++
                while (j <= m && D[j] != qq && length(delim) < 256) { delim = delim D[j]; j++ }
            } else {
                if (D[j] == "\\") j++
                while (j <= m && D[j] !~ /[[:space:];&|()<>`]/ && length(delim) < 256) { delim = delim D[j]; j++ }
                j--
            }
            hd = delim
            k = j
            continue
        }
        if (c == "\n") {
            if (check_segment()) deny()
            if (hd != "") { k = skip_heredoc(k, hd); hd = "" }
            continue
        }
        if (c == "$" && D[k + 1] == "(") { if (check_segment()) deny(); k++; continue }
        if (c ~ /[;&|()`{}]/) { if (check_segment()) deny(); continue }
        # A tab outside quotes ends a command (conservative: catches `x<TAB>npm`).
        if (c == "\t") { if (check_segment()) deny(); continue }
        if (c == " ") { finish_word(); continue }
        add(c)
    }
    if (check_segment()) deny()
    print "allow"
}')

if [ "$verdict" = "deny" ]; then
    printf '%s\n' '{"decision": "deny", "reason": "This project bans npm, npx, and pip. Use bun or bunx for JavaScript and uv (uv add, uv run, uv tool install) for Python."}'
else
    printf '%s\n' '{"decision": "allow"}'
fi
exit 0
