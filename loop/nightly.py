#!/usr/bin/env python3
"""Nightly: turn repeated corrections into rule proposals. Standard library only.

  python3 loop/nightly.py [--vault PATH] [--dry-run] [--scan-transcripts DIR]

1. Reads this month's Sessions/_learn/YYYY-MM.md and groups entries by type.
2. A theme is a type with 2 or more entries; words shared by 2 or more of its entries are shown.
3. Asks an agent to draft proposals. The command comes from the env var AGENT_CMD and the
   prompt is added as the last argument, so any CLI agent works:
     AGENT_CMD="claude -p"      AGENT_CMD="codex exec"
     AGENT_CMD="gemini -p"      AGENT_CMD="ollama run llama3"
4. Appends the proposals to Sessions/_learn/proposals.md as open items (P<n>).

--dry-run prints the grouping and the prompt, calls no agent, writes nothing.

--scan-transcripts DIR is a fallback for agents without hooks. It scans .jsonl, .json,
.txt and .md files in DIR changed in the last 24 hours for lines matching loop/phrases.txt
and appends them to this month's log as [unsorted] entries (not in dry-run).
"""
import argparse
import collections
import datetime
import glob
import json
import os
import re
import shlex
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

STOP = set("""the and for that this with from have were was not but you your they them then than into
onto when what which will would could should about after before been being also only just more most some
such very much many make made did does done wanted asked need needs want session source task""".split())
PROPOSAL = re.compile(r"^- P(\d+) ")


def words(text):
    return {w for w in re.findall(r"[a-z']{4,}", text.lower()) if w not in STOP}


def group(entries):
    """entries: (date, task, type, rest) -> {type: [entries]}"""
    out = collections.defaultdict(list)
    for e in entries:
        out[e[2]].append(e)
    return out


def themes(grouped):
    """Types with 2+ entries, plus words that 2+ of their entries share."""
    result = []
    for typ, items in sorted(grouped.items(), key=lambda kv: -len(kv[1])):
        if len(items) < 2:
            continue
        count = collections.Counter(w for _, _, _, rest in items for w in words(rest.split("| source")[0]))
        shared = [w for w, n in count.most_common(8) if n >= 2]
        result.append((typ, items, shared))
    return result


def build_prompt(found, profile_text):
    lines = [
        "You maintain the rules file of a coding agent. Below are correction log entries from this month, "
        "grouped by type. Draft at most 3 rule changes for the profile. One line each, in this exact form:",
        "RULE: <one imperative sentence> | WHY: <number of entries and types>",
        "Only write rules that the entries support. No headings, no extra text.",
        "",
    ]
    for typ, items, shared in found:
        lines.append(f"## {typ} ({len(items)} entries; shared words: {', '.join(shared) or 'none'})")
        for date, task, _, rest in items:
            lines.append(f"- {date} {task}: {rest}")
        lines.append("")
    lines += ["## Current profile (do not repeat rules already in it)", profile_text[:6144]]
    return "\n".join(lines)


def next_number(path):
    n = 0
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                m = PROPOSAL.match(line)
                if m:
                    n = max(n, int(m.group(1)))
    except OSError:
        pass
    return n + 1


def parse_rules(output):
    rules = []
    for line in output.splitlines():
        m = re.match(r"^\W*RULE:\s*(.+?)\s*\|\s*WHY:\s*(.+)$", line.strip())
        if m:
            rules.append((m.group(1).strip(), m.group(2).strip()))
    return rules[:3]


def run_agent(cmd, prompt):
    argv = shlex.split(cmd) + [prompt]
    r = subprocess.run(argv, capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        raise RuntimeError(f"AGENT_CMD failed ({r.returncode}): {r.stderr.strip()[:300]}")
    return r.stdout


def strings_in(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("text", "content", "prompt", "message", "input") or isinstance(v, (dict, list)):
                yield from strings_in(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from strings_in(v)


def scan_transcripts(folder, phrases_file, hours=24):
    """Return [(file, excerpt)] for lines that match a correction phrase."""
    phrases = common.read_phrases(phrases_file)
    since = time.time() - hours * 3600
    hits = []
    for path in sorted(glob.glob(os.path.join(folder, "**", "*"), recursive=True)):
        if not path.endswith((".jsonl", ".json", ".txt", ".md")) or not os.path.isfile(path):
            continue
        if os.path.getmtime(path) < since:
            continue
        with open(path, encoding="utf-8", errors="ignore") as f:
            for line in f:
                texts = [line]
                if path.endswith(".jsonl"):
                    try:
                        texts = list(strings_in(json.loads(line)))
                    except ValueError:
                        pass
                for t in texts:
                    if common.match_phrase(t, phrases) and len(t) < 2000:
                        hits.append((path, " ".join(t.split())[:160]))
    return hits


def log_unsorted(hits, vault):
    target = common.learn_file(vault)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    existing = open(target, encoding="utf-8").read() if os.path.exists(target) else ""
    today = datetime.date.today().isoformat()
    added = 0
    with open(target, "a", encoding="utf-8") as f:
        for path, excerpt in hits:
            line = f"- {today} transcript [unsorted]: did ? | wanted {excerpt} | source {os.path.basename(path)}"
            if excerpt in existing:
                continue
            f.write(line + "\n")
            existing += line
            added += 1
    return added


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vault")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--scan-transcripts", metavar="DIR")
    a = ap.parse_args()
    vault = common.vault_root(a.vault)
    here = os.path.dirname(os.path.abspath(__file__))

    if a.scan_transcripts:
        hits = scan_transcripts(a.scan_transcripts, os.path.join(here, "phrases.txt"))
        print(f"transcripts: {len(hits)} matching lines in the last 24h")
        for path, excerpt in hits[:20]:
            print(f"  {os.path.basename(path)}: {excerpt}")
        if not a.dry_run and hits:
            print(f"logged {log_unsorted(hits, vault)} new [unsorted] entries")

    log = common.learn_file(vault)
    grouped = group(common.parse_entries(log))
    total = sum(len(v) for v in grouped.values())
    print(f"{os.path.basename(log)}: {total} entries")
    for typ, items in sorted(grouped.items(), key=lambda kv: -len(kv[1])):
        print(f"  {typ:<11}{len(items)}")
    found = themes(grouped)
    if not found:
        print("themes: none (a theme needs 2 or more entries of one type)")
        return 0
    for typ, items, shared in found:
        print(f"theme: {typ} x{len(items)}  shared words: {', '.join(shared) or '-'}")

    profile = os.path.join(vault, "Areas", "profile.md")
    prompt = build_prompt(found, open(profile, encoding="utf-8").read() if os.path.exists(profile) else "")
    if a.dry_run:
        print(f"dry run: would call AGENT_CMD={os.environ.get('AGENT_CMD', '(unset)')!r} with a {len(prompt)} char prompt")
        return 0
    cmd = os.environ.get("AGENT_CMD")
    if not cmd:
        print("AGENT_CMD is not set, example: AGENT_CMD='claude -p' (see README)", file=sys.stderr)
        return 1
    try:
        rules = parse_rules(run_agent(cmd, prompt))
    except (RuntimeError, OSError, subprocess.TimeoutExpired) as e:
        print(f"nightly: {e}", file=sys.stderr)
        return 1
    if not rules:
        print("agent returned no RULE lines, nothing written")
        return 0
    target = os.path.join(common.learn_dir(vault), "proposals.md")
    n = next_number(target)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "a", encoding="utf-8") as f:
        for rule, why in rules:
            f.write(f"- P{n} [open] {rule} | why: {why}\n")
            print(f"proposed P{n}: {rule}")
            n += 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
