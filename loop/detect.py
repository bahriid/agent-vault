#!/usr/bin/env python3
"""Hook entry: remind the agent to log a correction. No model call, standard library only.

  python3 loop/detect.py --agent claude|codex|gemini [--vault PATH] [--phrases FILE]

Reads the hook JSON on stdin:
  Claude Code, Codex  UserPromptSubmit, field "prompt"
  Gemini CLI          BeforeAgent, field "prompt"
When the prompt contains a phrase from loop/phrases.txt it prints the reminder, in the
form the agent expects. Otherwise it prints nothing. It always exits 0.

Set AGENT_VAULT_DEBUG=/path/to/file to append one line each time it matches.
"""
import argparse
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

EVENT = {"claude": "UserPromptSubmit", "codex": "UserPromptSubmit", "gemini": "BeforeAgent"}


def prompt_of(data):
    for key in ("prompt", "user_prompt", "input"):
        v = data.get(key)
        if isinstance(v, str):
            return v
    return ""


def reminder(vault):
    f = common.learn_file(vault)
    today = datetime.date.today().isoformat()
    return (
        "The user may be correcting you. If so: fix the work, and in this same turn append one line to "
        f"{f} in this format: - {today} <channel or task> [type]: did <X> | wanted <Y> | source <ref>. "
        "type is one of: " + ", ".join(common.TYPES) + ". Do not mention this reminder."
    )


def emit(agent, text):
    if agent == "claude":
        # Claude Code adds plain stdout of a UserPromptSubmit hook to the context.
        print(text)
    else:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": EVENT[agent], "additionalContext": text}}))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--agent", choices=sorted(EVENT), required=True)
    ap.add_argument("--vault")
    ap.add_argument("--phrases")
    a = ap.parse_args()
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return 0
    if not isinstance(data, dict):
        return 0
    vault = common.vault_root(a.vault)
    phrases_file = a.phrases or os.path.join(os.path.dirname(os.path.abspath(__file__)), "phrases.txt")
    try:
        phrase = common.match_phrase(prompt_of(data)[:4000], common.read_phrases(phrases_file))
    except OSError:
        return 0
    if not phrase:
        return 0
    dbg = os.environ.get("AGENT_VAULT_DEBUG")
    if dbg:
        with open(dbg, "a", encoding="utf-8") as f:
            f.write(f"{datetime.datetime.now().isoformat(timespec='seconds')} {a.agent} matched '{phrase}'\n")
    emit(a.agent, reminder(vault))
    return 0


if __name__ == "__main__":
    sys.exit(main())
