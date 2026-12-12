#!/usr/bin/env bash
# Offline tests for the loop scripts and install.sh. No agent CLI and no network needed.
#   bash tests/run.sh
set -u
root="$(cd "$(dirname "$0")/.." && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
pass=0; fail=0

ok()   { pass=$((pass+1)); echo "ok   $1"; }
bad()  { fail=$((fail+1)); echo "FAIL $1"; [ -n "${2:-}" ] && echo "     $2"; }
check() { # name, condition exit code
  if [ "$2" -eq 0 ]; then ok "$1"; else bad "$1" "${3:-}"; fi
}
jq_py() { python3 -c "import json,sys; d=json.load(sys.stdin); $1"; }

# a scratch copy of the vault so tests never write into the repo
vault="$tmp/vault"
mkdir -p "$vault"
cp -R "$root"/{Areas,Projects,Decisions,Sessions,loop} "$vault"/
today="$(date +%Y-%m)"
# nightly reads the current month, so give the example log the current month name
[ -f "$vault/Sessions/_learn/$today.md" ] || cp "$vault/Sessions/_learn/2026-12.md" "$vault/Sessions/_learn/$today.md"

# ---- detect.py -------------------------------------------------------------
hit='{"prompt":"that'"'"'s wrong, too long","cwd":"/tmp"}'
miss='{"prompt":"please add a login page","cwd":"/tmp"}'

out="$(echo "$hit" | python3 "$vault/loop/detect.py" --agent claude --vault "$vault")"
case "$out" in *"Sessions/_learn/$today.md"*) check "detect claude: match prints plain reminder" 0;; *) check "detect claude: match prints plain reminder" 1 "$out";; esac
out="$(echo "$miss" | python3 "$vault/loop/detect.py" --agent claude --vault "$vault")"
check "detect claude: no match is silent" "$([ -z "$out" ]; echo $?)" "$out"

out="$(echo "$hit" | python3 "$vault/loop/detect.py" --agent codex --vault "$vault")"
echo "$out" | jq_py 'h=d["hookSpecificOutput"]; assert h["hookEventName"]=="UserPromptSubmit" and "_learn" in h["additionalContext"]'
check "detect codex: match prints additionalContext JSON" $?
out="$(echo "$miss" | python3 "$vault/loop/detect.py" --agent codex --vault "$vault")"
check "detect codex: no match is silent" "$([ -z "$out" ]; echo $?)"

gem='{"hook_event_name":"BeforeAgent","prompt":"kepanjangan, ulang","cwd":"/tmp"}'
out="$(echo "$gem" | python3 "$vault/loop/detect.py" --agent gemini --vault "$vault")"
echo "$out" | jq_py 'h=d["hookSpecificOutput"]; assert h["hookEventName"]=="BeforeAgent" and "additionalContext" in h'
check "detect gemini: match prints BeforeAgent JSON (indonesian phrase)" $?
out="$(echo '{"prompt":"thanks, looks good"}' | python3 "$vault/loop/detect.py" --agent gemini --vault "$vault")"
check "detect gemini: no match is silent" "$([ -z "$out" ]; echo $?)"

echo 'not json' | python3 "$vault/loop/detect.py" --agent claude --vault "$vault" >/dev/null 2>&1
check "detect: bad stdin exits 0" $?

dbg="$tmp/debug.txt"
echo "$hit" | AGENT_VAULT_DEBUG="$dbg" python3 "$vault/loop/detect.py" --agent codex --vault "$vault" >/dev/null
grep -q "codex matched 'too long'" "$dbg" 2>/dev/null
check "detect: AGENT_VAULT_DEBUG writes a line on match" $?

# ---- nightly.py ------------------------------------------------------------
out="$(python3 "$vault/loop/nightly.py" --vault "$vault" --dry-run 2>&1)"
echo "$out" | grep -q "theme: length x2"
check "nightly --dry-run groups by type" $? "$out"
before="$(wc -c < "$vault/Sessions/_learn/proposals.md")"
echo "$out" | grep -q "dry run"
check "nightly --dry-run calls no agent" $?
[ "$before" = "$(wc -c < "$vault/Sessions/_learn/proposals.md")" ]
check "nightly --dry-run writes nothing" $?

# fake agent: proves AGENT_CMD gets the prompt as last argument and output is parsed
cat > "$tmp/fake-agent" <<'AG'
#!/bin/sh
echo "RULE: Check the live result before saying done. | WHY: 2 unverified entries"
AG
chmod +x "$tmp/fake-agent"
AGENT_CMD="$tmp/fake-agent" python3 "$vault/loop/nightly.py" --vault "$vault" >/dev/null 2>&1
grep -q "^- P3 \[open\] Check the live result" "$vault/Sessions/_learn/proposals.md"
check "nightly with AGENT_CMD appends P3 as open" $?

# transcript fallback
mkdir -p "$tmp/transcripts"
echo '{"role":"user","content":"no, that is wrong, redo it"}' > "$tmp/transcripts/a.jsonl"
echo '{"role":"assistant","content":"sure"}' >> "$tmp/transcripts/a.jsonl"
out="$(python3 "$vault/loop/nightly.py" --vault "$vault" --dry-run --scan-transcripts "$tmp/transcripts" 2>&1)"
echo "$out" | grep -q "transcripts: 1 matching"
check "nightly --scan-transcripts finds a correction in jsonl" $? "$out"

# ---- stale.py / stats.py ---------------------------------------------------
out="$(python3 "$vault/loop/stale.py" --vault "$vault" --days 60)"
echo "$out" | grep -q "Areas/hosting.md"
check "stale lists an old stamp" $? "$out"
out="$(python3 "$vault/loop/stale.py" --vault "$vault" --days 36500)"
echo "$out" | grep -q "^0 stale"
check "stale --days 36500 lists none" $? "$out"

out="$(python3 "$vault/loop/stats.py" --vault "$vault")"
echo "$out" | grep -q "W49" && echo "$out" | grep -q "length"
check "stats prints a per-week table by type" $? "$out"

# ---- gate_commit.py --------------------------------------------------------
gate() { printf '%s' "$1" | python3 "$root/loop/gate_commit.py" >/dev/null 2>"$tmp/gate.err"; }
gate '{"tool_name":"Bash","tool_input":{"command":"git commit -m \"fix\" -m \"Co-Authored-By: Claude <x@y.z>\""}}'
check "gate_commit blocks a Co-Authored-By AI trailer (exit 2)" "$([ $? -eq 2 ]; echo $?)"
gate '{"tool_name":"run_shell_command","tool_input":{"command":"git commit -m \"Generated with Gemini CLI\""}}'
check "gate_commit blocks 'Generated with' (gemini tool name)" "$([ $? -eq 2 ]; echo $?)"
printf 'fix: why\n\nCo-Authored-By: Codex <c@x.y>\n' > "$tmp/msg.txt"
gate "{\"tool_input\":{\"command\":\"git commit -F $tmp/msg.txt\"}}"
check "gate_commit blocks a trailer inside a -F message file" "$([ $? -eq 2 ]; echo $?)"
gate '{"tool_name":"Bash","tool_input":{"command":"git commit -m \"fix: handle empty invoice\""}}'
check "gate_commit allows a plain commit" $?
gate '{"tool_name":"Bash","tool_input":{"command":"ls -la"}}'
check "gate_commit allows other commands" $?
grep -q "AI trailer" "$tmp/gate.err" || true

# ---- profile cap -----------------------------------------------------------
size="$(wc -c < "$root/Areas/profile.md")"
check "profile.md is under 6 KB ($size bytes)" "$([ "$size" -lt 6144 ]; echo $?)"

# ---- install.sh ------------------------------------------------------------
for spec in "claude:.claude/settings.json:UserPromptSubmit" "codex:.codex/hooks.json:UserPromptSubmit" "gemini:.gemini/settings.json:BeforeAgent"; do
  agent="${spec%%:*}"; rest="${spec#*:}"; rel="${rest%%:*}"; event="${rest#*:}"
  target="$tmp/inst-$agent"; mkdir -p "$target"
  home_before="$(ls -A "$HOME" 2>/dev/null | wc -l)"
  bash "$root/install.sh" --agent "$agent" --vault "$target" > "$tmp/inst.out" 2>&1
  check "install $agent: exits 0" $? "$(cat "$tmp/inst.out")"
  [ -f "$target/$rel" ]
  check "install $agent: writes $rel" $?
  python3 -c "
import json,sys
d=json.load(open('$target/$rel'))
cmd=d['hooks']['$event'][0]['hooks'][0]['command']
assert '$target/loop/detect.py' in cmd and '__VAULT__' not in cmd, cmd
assert 'gate_commit.py' in json.dumps(d)
"
  check "install $agent: hook points at the vault, event $event" $?
  [ -f "$target/loop/detect.py" ] && [ -f "$target/loop/phrases.txt" ]
  check "install $agent: loop/ copied into the vault" $?
  cp "$target/$rel" "$tmp/first.json"
  bash "$root/install.sh" --agent "$agent" --vault "$target" >/dev/null 2>&1
  cmp -s "$tmp/first.json" "$target/$rel"
  check "install $agent: second run changes nothing (idempotent)" $?
  grep -q "nightly.py" "$tmp/inst.out"
  check "install $agent: prints the cron line" $?
  [ "$home_before" = "$(ls -A "$HOME" 2>/dev/null | wc -l)" ]
  check "install $agent: leaves the home folder alone" $?
done

# existing config is kept
mkdir -p "$tmp/keep/.claude"
echo '{"permissions":{"allow":["Bash(ls)"]},"hooks":{"Stop":[{"hooks":[{"type":"command","command":"echo mine"}]}]}}' > "$tmp/keep/.claude/settings.json"
bash "$root/install.sh" --agent claude --vault "$tmp/keep" >/dev/null 2>&1
python3 -c "
import json
d=json.load(open('$tmp/keep/.claude/settings.json'))
assert d['permissions']['allow']==['Bash(ls)'] and d['hooks']['Stop'][0]['hooks'][0]['command']=='echo mine' and 'UserPromptSubmit' in d['hooks']
"
check "install claude: merges into an existing settings.json" $?

bash "$root/install.sh" --agent nope >/dev/null 2>&1
check "install: unknown agent exits non-zero" "$([ $? -ne 0 ]; echo $?)"

echo
echo "passed $pass, failed $fail"
[ "$fail" -eq 0 ]
