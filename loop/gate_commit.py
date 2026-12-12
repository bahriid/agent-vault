#!/usr/bin/env python3
"""Example gate: block `git commit` commands that carry an AI trailer.

A gate is a hook that runs BEFORE a tool call and can refuse it. This one is the pattern:
read the hook JSON, look at the shell command, exit 2 with the reason on stderr to block.
Claude Code, Codex and Gemini CLI all treat exit code 2 from a pre-tool hook as "block,
and show stderr to the model".

  Claude Code / Codex  PreToolUse, tool_input.command
  Gemini CLI           BeforeTool (run_shell_command), tool_input.command

Blocks: Co-Authored-By lines naming an AI, "Generated with ...", robot emoji. A commit
message passed with -F/--file is read and checked too.

This gate reads the command line, so it is a guard rail for an agent, not a security
boundary. For a hard guarantee, add the same TRACE check to git's own commit-msg hook,
which sees the final message however it was supplied.
"""
import json
import os
import re
import shlex
import sys

TRACE = re.compile(
    r"co-authored-by:.*(claude|anthropic|gemini|openai|codex|copilot|chatgpt)"
    r"|noreply@anthropic\.com|generated (with|by) \[?(claude|gemini|codex|chatgpt|copilot|ai\b)"
    "|\U0001F916",
    re.I,
)
# Any command that mentions git is checked, so global options (-c, -C, --no-pager) cannot slip past.
USES_GIT = re.compile(r"\bgit\b")


def command_of(data):
    ti = data.get("tool_input") or {}
    if isinstance(ti, dict):
        for key in ("command", "cmd"):
            v = ti.get(key)
            if isinstance(v, list):
                v = " ".join(v)
            if isinstance(v, str):
                return v
    return ""


def check(cmd, cwd=""):
    """Return a reason string if the command must be blocked, else ''."""
    if not USES_GIT.search(cmd):
        return ""
    if TRACE.search(cmd):
        return "the commit command carries an AI trailer"
    try:
        parts = shlex.split(cmd)
    except ValueError:
        parts = cmd.split()
    for i, p in enumerate(parts):
        path = ""
        short = re.match(r"^-[A-Za-z]*F(.*)$", p)  # -F, -aF, -Fmsg.txt
        long_ = re.match(r"^--fi(?:l(?:e)?)?(?:=(.*))?$", p)  # --fi, --fil, --file[=path]
        m = short or long_
        if m:
            path = m.group(1) or (parts[i + 1] if i + 1 < len(parts) else "")
        if path:
            if not os.path.isabs(path) and cwd:
                path = os.path.join(cwd, path)
            try:
                with open(path, encoding="utf-8", errors="ignore") as f:
                    if TRACE.search(f.read()):
                        return f"the message file {path} carries an AI trailer"
            except OSError:
                pass
    return ""


def main():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return 0
    if not isinstance(data, dict):
        return 0
    why = check(command_of(data), data.get("cwd", ""))
    if why:
        print(f"gate_commit: {why}. Remove the AI trailer and commit again with one plain line.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
