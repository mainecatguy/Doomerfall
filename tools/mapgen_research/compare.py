"""Shared map generator research: town raster vs span-grid prototype, from run_cases.py output.

Usage: python tools/mapgen_research/compare.py <run_cases out dir>

For each town_<group> folder it reads the raster report (<slug>.fidelity.csv) and the span report
(span/<slug>.fidelity.csv) and prints, per location: both headlines, a headline rebuilt from the per-class rows (to
check the class rows add up), and a "hybrid" estimate that takes the span map's rows but the raster map's flat-floor
rows (the town raster writes terrain as exact triangles; the span grid samples it per cell and rounds to 4 units).
It also prints the three failure cases (reached tiers summed) from both reports.
"""
import csv
import glob
import os
import re
import sys

CLASSES = ("axis walls", "45-degree walls", "other walls", "flat floors", "slopes", "steep floors", "flat ceilings", "sloped ceilings")
CASES = ("walkable top missing", "phantom wall", "invisible ledge")


def rows(path):
    by = {}
    head = None
    for r in csv.DictReader(open(path, encoding="utf-8")):
        if r["direction"] == "headline":
            head = float(r["mean"])
        elif r["tier"] in CLASSES:
            by[(r["direction"], r["tier"])] = (float(r["area"]), float(r["mean"]))
    return head, by


def rebuilt(by):
    num = sum(a * m for a, m in by.values())
    den = sum(a for a, _ in by.values())
    return num / den if den else 0


def cases(report):
    found = {}
    for line in open(report, encoding="utf-8"):
        m = re.match(r"\s+(walkable top missing|phantom wall|invisible ledge)\s+(\d.*)", line)
        if m:
            bad = [float(x) for x in re.findall(r"([\d.]+) /", m.group(2))]
            total = [float(x) for x in re.findall(r"/ ([\d.]+)", m.group(2))]
            found[m.group(1)] = (sum(bad[:3]), sum(total[:3]), bad[:3])
    return found


def main():
    out = sys.argv[1]
    print("| Group | Raster headline | Span headline | Span rebuilt | Hybrid estimate | Top missing r / s (M) | Top missing levitation r / s (M) | Phantom wall r / s (M) | Invisible ledge r / s (M) |")
    print("|---|---|---|---|---|---|---|---|---|")
    for town in sorted(glob.glob(os.path.join(out, "town_*"))):
        span = glob.glob(os.path.join(town, "span", "*.fidelity.csv"))
        if not span:
            continue
        slug = os.path.basename(span[0])[:-len(".fidelity.csv")]
        rh, rb = rows(os.path.join(town, slug + ".fidelity.csv"))
        sh, sb = rows(span[0])
        hybrid = dict(sb)
        for d in ("mesh_to_collision", "collision_to_mesh"):
            hybrid.pop((d, "flat floors"), None)
            if (d, "flat floors") in rb:
                hybrid[(d, "flat floors")] = rb[(d, "flat floors")]
        rc = cases(os.path.join(town, slug + ".fidelity.txt"))
        sc = cases(os.path.join(town, "span", slug + ".fidelity.txt"))

        def pair(name, lev=False):
            a, b = rc.get(name), sc.get(name)
            if not a or not b:
                return "-"
            if lev:
                return f"{a[2][2] / 1e6:.2f} / {b[2][2] / 1e6:.2f}"
            return f"{a[0] / 1e6:.2f} / {b[0] / 1e6:.2f}"
        print(f"| {os.path.basename(town)[5:]} ({slug}) | {rh:.4f} | {sh:.4f} | {rebuilt(sb):.4f} | {rebuilt(hybrid):.4f} | {pair(CASES[0])} | {pair(CASES[0], True)} | {pair(CASES[1])} | {pair(CASES[2])} |")


if __name__ == "__main__":
    main()
