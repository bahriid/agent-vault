#!/usr/bin/env python3
"""List `verified: YYYY-MM-DD` stamps older than N days (default 60).

  python3 loop/stale.py [--days N] [--vault PATH]

Sessions/ and Decisions/ are skipped: their stamps describe a past state on purpose.
Prints one line per stale stamp, oldest first, then a total. Exit code is always 0.
"""
import argparse
import datetime
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

STAMP = re.compile(r"verified:\s*(\d{4}-\d{2}-\d{2})")
SKIP = {"Sessions", "Decisions", ".git", "loop", "tests", "adapters", "node_modules"}


def find_stale(vault, days, today=None):
    today = today or datetime.date.today()
    cutoff = (today - datetime.timedelta(days=days)).isoformat()
    rows, total = [], 0
    for d, dirs, files in os.walk(vault):
        dirs[:] = [x for x in dirs if x not in SKIP]
        for name in files:
            if not name.endswith(".md"):
                continue
            path = os.path.join(d, name)
            with open(path, encoding="utf-8", errors="ignore") as f:
                for n, line in enumerate(f, 1):
                    for stamp in STAMP.findall(line):
                        total += 1
                        if stamp < cutoff:
                            age = (today - datetime.date.fromisoformat(stamp)).days
                            rows.append((stamp, os.path.relpath(path, vault), n, age))
    return sorted(rows), total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=60)
    ap.add_argument("--vault")
    a = ap.parse_args()
    rows, total = find_stale(common.vault_root(a.vault), a.days)
    for stamp, rel, n, age in rows:
        print(f"{stamp}  {age:4d}d  {rel}:{n}")
    print(f"{len(rows)} stale of {total} stamps (older than {a.days} days)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
