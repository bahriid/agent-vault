#!/usr/bin/env python3
"""Corrections per ISO week, by type. Reads every Sessions/_learn/YYYY-MM.md.

  python3 loop/stats.py [--vault PATH]

A rule or gate earns its place when its type drops in the weeks after it lands.
"""
import argparse
import collections
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402


def collect(vault):
    rows = collections.defaultdict(collections.Counter)
    seen = set()
    for path in sorted(glob.glob(os.path.join(common.learn_dir(vault), "[0-9][0-9][0-9][0-9]-[0-9][0-9].md"))):
        for date, task, typ, rest in common.parse_entries(path):
            key = (date, task, typ, rest)
            if key in seen:
                continue
            seen.add(key)
            iso = date.isocalendar()
            rows[typ][f"{iso[0]}-W{iso[1]:02d}"] += 1
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vault")
    a = ap.parse_args()
    rows = collect(common.vault_root(a.vault))
    if not rows:
        print("no corrections logged yet")
        return 0
    weeks = sorted({w for r in rows.values() for w in r})
    print("corrections per ISO week")
    print(f"{'type':<12}" + "".join(f"{w[5:]:>6}" for w in weeks) + f"{'total':>7}")
    for typ in sorted(rows, key=lambda t: -sum(rows[t].values())):
        print(f"{typ:<12}" + "".join(f"{rows[typ].get(w, 0):>6}" for w in weeks) + f"{sum(rows[typ].values()):>7}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
