#!/usr/bin/env bash
# Install the hook wiring for one agent into the PROJECT-level config of a vault.
# Never touches your global config (~/.claude, ~/.codex, ~/.gemini). Safe to run twice.
#
#   ./install.sh --agent claude|codex|gemini [--vault PATH]
#
# --vault defaults to the folder this script is in. If it is another folder, loop/ is copied there.
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
agent=""
vault="$here"
while [ $# -gt 0 ]; do
  case "$1" in
    --agent) agent="${2:-}"; shift 2 ;;
    --vault) vault="${2:-}"; shift 2 ;;
    -h|--help) sed -n '2,8p' "$0"; exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
done

case "$agent" in
  claude) src="$here/adapters/claude-code/settings.json"; dest_rel=".claude/settings.json" ;;
  codex)  src="$here/adapters/codex/hooks.json";          dest_rel=".codex/hooks.json" ;;
  gemini) src="$here/adapters/gemini/settings.json";      dest_rel=".gemini/settings.json" ;;
  *) echo "usage: install.sh --agent claude|codex|gemini [--vault PATH]" >&2; exit 2 ;;
esac

[ -d "$vault" ] || { echo "vault folder not found: $vault" >&2; exit 1; }
vault="$(cd "$vault" && pwd)"

if [ "$vault" != "$here" ]; then
  mkdir -p "$vault/loop"
  cp "$here"/loop/*.py "$vault/loop/"
  # keep the vault's own phrase list if it has one
  [ -f "$vault/loop/phrases.txt" ] || cp "$here/loop/phrases.txt" "$vault/loop/"
fi

dest="$vault/$dest_rel"
mkdir -p "$(dirname "$dest")"

python3 - "$src" "$dest" "$vault" <<'PY'
import json, os, sys
src, dest, vault = sys.argv[1:4]
new = json.loads(open(src).read().replace("__VAULT__", vault))
old = json.load(open(dest)) if os.path.exists(dest) else {}

def script(cmd):
    for name in ("detect.py", "gate_commit.py"):
        if name in cmd:
            return name

def ours(group):
    return {script(h.get("command", "")) for h in group.get("hooks", [])} - {None}

merged = dict(old)
for key, value in new.items():
    if key != "hooks":
        merged.setdefault(key, value)
        continue
    hooks = merged.setdefault("hooks", {})
    for event, groups in value.items():
        current = hooks.setdefault(event, [])
        # replace our earlier entries (path may have moved), keep everything else
        current[:] = [g for g in current if not ours(g) & set().union(*[ours(n) for n in groups])]
        current.extend(groups)
json.dump(merged, open(dest, "w"), indent=2)
open(dest, "a").write("\n")
PY

echo "installed $agent hooks: $dest"
echo
echo "Nightly proposals (add with crontab -e; pick the agent you use):"
echo "  30 23 * * * AGENT_CMD=\"claude -p\" python3 \"$vault/loop/nightly.py\" --vault \"$vault\""
echo "  other AGENT_CMD values: \"codex exec\", \"gemini -p\", \"ollama run llama3\""
