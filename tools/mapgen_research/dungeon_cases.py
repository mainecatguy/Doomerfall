"""Shared map generator research: the metric's failure cases for a few named dungeons.

Usage: python tools/mapgen_research/dungeon_cases.py --converter <exe> --out <dir outside the repo> <map id> [...]
Prints each dungeon's headline and its case lines (walkable top missing, phantom wall, invisible ledge by tier).
"""
import argparse
import os
import re
import subprocess

ap = argparse.ArgumentParser()
ap.add_argument("--converter", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("ids", nargs="+")
a = ap.parse_args()
for i in a.ids:
    work = os.path.join(a.out, "dungeon_" + i)
    os.makedirs(work, exist_ok=True)
    p = subprocess.run([a.converter, "#" + i, "--out", work, "--fidelity", work], capture_output=True, text=True)
    m = re.search(r"^FIDELITY (\S+) headline (\S+)", p.stdout, re.M)
    print(f"== {i} exit {p.returncode} headline {m.group(2) if m else '?'}", flush=True)
    if m:
        for line in open(os.path.join(work, m.group(1) + ".fidelity.txt"), encoding="utf-8"):
            if re.match(r"\s+(walkable top missing|phantom wall|invisible ledge)", line):
                print(line.rstrip(), flush=True)
