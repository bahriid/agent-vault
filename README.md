# agent-vault

A markdown vault your coding agent reads at the start of every session, plus a small loop that logs each time you correct it and turns repeated corrections into rule proposals. It works with Claude Code, Codex CLI, Gemini CLI, or any CLI agent that can read a file.

Interactive walkthrough: https://bahri.id/agent-vault
Article: [EN](https://bahri.id/blog/claude-code-learns-from-corrections) / [ID](https://bahri.id/blog/claude-code-belajar-dari-koreksi)

## The four layers

| Layer | What it is | Where |
|---|---|---|
| 1. Profile | One rules file, 6 KB max, read every session | `Areas/profile.md` |
| 2. Memory | Markdown pages with `verified:` stamps | `Projects/`, `Areas/`, `Decisions/`, `Sessions/` |
| 3. Correction loop | Hook, typed log, nightly proposals | `loop/`, `Sessions/_learn/` |
| 4. Gates | Scripts that block a tool call | `loop/gate_commit.py` (one example) |

The rules for the agent live in one file, `AGENTS.md`. `CLAUDE.md` and `GEMINI.md` only import it.

## Quick start

Clone this repo, replace "Dana" in `Areas/profile.md` with yourself, then install the hooks for your agent. Python 3 is the only dependency.

```sh
git clone https://github.com/bahriid/agent-vault
```

Claude Code:
```sh
cd agent-vault
./install.sh --agent claude
claude
```

Codex CLI:
```sh
cd agent-vault
./install.sh --agent codex
codex
```

Gemini CLI:
```sh
cd agent-vault
./install.sh --agent gemini
gemini
```

`install.sh` writes the project-level config only (`.claude/settings.json`, `.codex/hooks.json`, `.gemini/settings.json`). It never touches your global config. Run it again any time; it merges and does not duplicate. Use `--vault PATH` to install into a vault you already have (it copies `loop/` there).

Then say "that's wrong, too long" in a prompt. The hook adds a reminder, and the agent appends one line to `Sessions/_learn/YYYY-MM.md`.

Agent notes:
- Claude Code: hooks load from the project settings. In interactive mode accept the workspace trust prompt.
- Codex: project hooks run only when the folder is trusted (`[projects."/path"] trust_level = "trusted"` in `~/.codex/config.toml`) and the hooks are reviewed once with `/hooks`.
- Gemini CLI: project hooks run only in a trusted folder. The first run prints a warning that lists the hooks, then trusts them.
- Any other agent: point it at `AGENTS.md`, and run `loop/nightly.py --scan-transcripts DIR` on its transcripts (see below).

## The loop

```
you correct the agent -> detect.py reminds it -> it logs one typed line
  -> nightly.py finds themes (2+ entries of one type) -> proposal P<n> in proposals.md
  -> you say "apply P<n>" or "skip P<n>" -> profile.md changes (only this way)
```

Log line:
```
- 2026-12-09 invoice export [unverified]: did report done without opening the PDF | wanted the PDF checked first | source session invoice-tool
```
Types: `scope`, `length`, `unverified`, `handoff`, `permission`, `guess`.

Scripts, all in `loop/`:

| Script | Does |
|---|---|
| `detect.py --agent claude\|codex\|gemini` | Hook entry. Matches `phrases.txt` (English and Indonesian, edit freely). Silent when nothing matches. |
| `nightly.py [--dry-run] [--scan-transcripts DIR]` | Groups this month's log, asks an agent for proposals. `--dry-run` calls no agent. |
| `stale.py [--days 60]` | Lists `verified:` stamps older than N days. |
| `stats.py` | Corrections per ISO week, by type. |
| `gate_commit.py` | Example gate: blocks `git commit` with an AI trailer. |

Nightly, with any agent. The prompt is passed as the last argument:
```sh
AGENT_CMD="claude -p" python3 loop/nightly.py          # or "codex exec", "gemini -p", "ollama run llama3"
```
Cron line (also printed by `install.sh`):
```
30 23 * * * AGENT_CMD="claude -p" python3 /path/to/vault/loop/nightly.py --vault /path/to/vault
```
For an agent without hooks, add `--scan-transcripts DIR`. It scans `.jsonl`, `.json`, `.txt` and `.md` files changed in the last 24 hours and logs matching lines as `[unsorted]` for you to sort.

To write your own gate, copy `gate_commit.py`: read the hook JSON on stdin, check `tool_input.command`, exit 2 with the reason on stderr to block.

## Saving tokens

Cost follows context size, not the amount of work. About 90% of a long session is tool output.

- The main session thinks and talks. Reads of many files, builds, tests and screenshots go to a subagent, which returns a short summary with paths and line numbers.
- Run subagents on a cheaper model than the main session.
- Write a handoff file (goal, state, what failed, next step) before auto-compact, and point the next session at it.
- When a big session has been idle past the prompt-cache window (about an hour), start a new one from the recap.

## Status per agent

| Agent | Hook config file | Checked here |
|---|---|---|
| Claude Code 2.1 | `.claude/settings.json` | detect hook fires and the context reaches the model; commit gate blocks a real commit |
| Codex CLI 0.166 | `.codex/hooks.json` | detect hook fires and the context reaches the model; commit gate untested live (no working login on the test machine; only the stdin format is assumed) |
| Gemini CLI 0.66 | `.gemini/settings.json` | detect hook fires and the context reaches the model; commit gate untested live (the model stream failed on the test machine) |

The offline tests (`bash tests/run.sh`) cover all three formats.

## Tests

```sh
bash tests/run.sh
```

## License

MIT
