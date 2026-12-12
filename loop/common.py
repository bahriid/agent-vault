"""Shared helpers for the loop scripts. Python 3 standard library only."""
import datetime
import os
import re

TYPES = ("scope", "length", "unverified", "handoff", "permission", "guess")
# - YYYY-MM-DD <channel or task> [type]: did <X> | wanted <Y> | source <ref>
ENTRY = re.compile(r"^- (\d{4})-(\d\d)-(\d\d) (.*?)(?: \[(\w+)\])?: (.*)$")


def vault_root(arg=None):
    """--vault, then $AGENT_VAULT, then the folder above loop/."""
    if arg:
        return os.path.abspath(arg)
    if os.environ.get("AGENT_VAULT"):
        return os.path.abspath(os.environ["AGENT_VAULT"])
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def learn_dir(vault):
    return os.path.join(vault, "Sessions", "_learn")


def learn_file(vault, month=None):
    month = month or datetime.date.today().strftime("%Y-%m")
    return os.path.join(learn_dir(vault), month + ".md")


def read_phrases(path):
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip().lower()
            if line and not line.startswith("#"):
                out.append(line)
    return out


def match_phrase(text, phrases):
    t = text.lower()
    t = t.replace("’", "'")  # curly apostrophe
    for p in phrases:
        if p in t:
            return p
    return None


def parse_entries(path):
    """Yield (date, task, type, rest) for each log line."""
    try:
        f = open(path, encoding="utf-8")
    except OSError:
        return
    with f:
        for line in f:
            m = ENTRY.match(line.rstrip("\n"))
            if m:
                y, mo, d, task, typ, rest = m.groups()
                yield datetime.date(int(y), int(mo), int(d)), task, typ or "untyped", rest
