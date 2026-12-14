"""Summarises every finished exact_parity.py place: the total-shape table and the problems ranked worst first.

Usage: python tools/collision_check/summarize.py <parity root> <pictures root> [--top 4]
For each <parity root>/<place>/parity/exact_parity.txt: prints one markdown row (samples, free space on each side,
agreement, invisible walls, missing geometry, missing floor), runs clusters.py on the place, and then lists the
largest problems over all places.
"""
import argparse
import csv
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def num(text, pattern):
    m = re.search(pattern, text)
    return int(m.group(1)) if m else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("pics")
    ap.add_argument("--top", type=int, default=4)
    a = ap.parse_args()
    rows, problems = [], []
    for place in sorted(os.listdir(a.root)):
        report = os.path.join(a.root, place, "parity", "exact_parity.txt")
        if not os.path.exists(report):
            continue
        t = open(report).read()
        n = num(t, r"exact parity: (\d+) sample points")
        dff, dmf = num(t, r"Daggerfall free (\d+)"), num(t, r"Doom free (\d+)")
        wall, miss = num(t, r"invisible walls \(.*?\): (\d+)"), num(t, r"missing geometry \(.*?\): (\d+)")
        floor, edge = num(t, r"missing floor \(.*?\): (\d+)"), num(t, r"open edge \(.*?\): (\d+)")
        blocked = n - dff
        rows.append(f"| {place} | {n:,} | {dff:,} | {dmf:,} | {blocked:,} | {wall:,} ({100.0 * wall / max(n, 1):.3f}%) | "
                    f"{miss:,} ({100.0 * miss / max(blocked, 1):.1f}% of blocked) | {floor:,} | {edge:,} |")
        out = os.path.join(a.pics, place)
        subprocess.run([sys.executable, os.path.join(HERE, "clusters.py"), os.path.join(a.root, place), out, "--top", str(a.top)],
                       capture_output=True, text=True)
        tsv = os.path.join(out, "problems.tsv")
        if os.path.exists(tsv):
            for r in csv.DictReader(open(tsv), delimiter="\t"):
                problems.append((int(r["samples"]), place, r))
    print("| Place | Samples | Daggerfall free | Doom free | Daggerfall blocked | Invisible walls | Missing geometry | Missing floor | Open edge (map rim) |")
    print("|---|---|---|---|---|---|---|---|---|")
    print("\n".join(rows))
    print()
    print("| Rank | Place | Kind | Centre x,y | Floor | Size (w x d) | Samples | Example | Picture |")
    print("|---|---|---|---|---|---|---|---|---|")
    for k, (s, place, r) in enumerate(sorted(problems, key=lambda p: -p[0])[:40], 1):
        print(f"| {k} | {place} | {r['kind']} | {r['centre_x']},{r['centre_y']} | {r['floor']} | {r['width']} x {r['depth']} | "
              f"{s} | {r['example']} | {os.path.basename(r['picture']) if r['picture'] else ''} |")


if __name__ == "__main__":
    main()
