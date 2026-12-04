"""Sorts exact_parity.py's invisible-wall samples by cause (test tool).

Usage: python parity_causes.py <parity out dir> [dungeon slug ...]
Reads <out>/<slug>/parity/mismatches.txt and the map's TEXTMAP (<out>/<slug>/<slug>.wad). Causes:
  ledge rim      Doom's floor under the box is 24 to 27 above the sample (a ledge just over the step). Daggerfall's
                 capsule has a round bottom, so it overhangs such a ledge by up to about 8 units before touching it;
                 Doom's flat box stops at the edge. A body-shape difference, not a wall.
  slope headroom Doom's floor under the box is higher than the sample and the room left under Doom's ceiling there is
                 less than the body: the box reads a sloped floor at its highest point under the box (Doom's slope
                 rule, work/backlog/exact-collision-gameplay-effects.md), where the capsule stands at its centre.
  raised floor   Doom's floor is more than 27 above the sample with room for the body (a step Daggerfall climbs).
  line: <kind>   a line blocks the box: one-sided, blocking flag, 3D midtex (one-level wall), or none of those (an
                 opening too low or too narrow between sectors).
"""
import collections
import os
import re
import struct
import sys

STEP, HEIGHT = 24, 56


def textmap(wad):
    data = open(wad, "rb").read()
    n, off = struct.unpack("<ii", data[4:12])
    for i in range(n):
        pos, size, name = struct.unpack("<ii8s", data[off + 16 * i: off + 16 * i + 16])
        if name.rstrip(b"\0") == b"TEXTMAP":
            return data[pos:pos + size].decode("ascii", "replace")
    raise SystemExit("no TEXTMAP in " + wad)


def line_kinds(text):
    kinds = []
    for block in re.finditer(r"linedef\s*\{([^}]*)\}", text):
        b = block.group(1)
        if "midtex3d = true" in b: kinds.append("3D midtex (one-level wall)")
        elif "sideback" not in b: kinds.append("one-sided")
        elif "blocking = true" in b: kinds.append("blocking flag")
        else: kinds.append("opening")
    return kinds


def diff(base, out, slugs):
    """--base <dir>: samples that became or stopped being mismatches, and the places (64-unit cubes) of new ones."""
    for slug in slugs:
        rows = [{"\t".join(r.split("\t")[:4]): r for r in open(os.path.join(d, slug, "parity", "mismatches.txt")).read().splitlines()} for d in (base, out)]
        new = [rows[1][k] for k in rows[1].keys() - rows[0].keys()]  # by sample, not by line number (lines renumber)
        gone = [rows[0][k] for k in rows[0].keys() - rows[1].keys()]
        count = lambda s, k: sum(1 for r in s if r.startswith(k))
        print(f"{slug}: invisible +{count(new, 'invisible')} -{count(gone, 'invisible')}, missing geometry +{count(new, 'missing geometry')} -{count(gone, 'missing geometry')}")
        places = collections.Counter()
        for r in new:
            if not r.startswith("invisible"): continue
            _, x, y, f, why = r.split("\t")
            places[(int(float(x) // 64 * 64), int(float(y) // 64 * 64), int(float(f) // 64 * 64), why.split(",")[0] if "line" in why else "floor")] += 1
        for p, n in places.most_common(5): print(f"   {n} new at {p}")


def main():
    args = sys.argv[1:]
    base = None
    if "--base" in args:
        base = args[args.index("--base") + 1]; del args[args.index("--base"):args.index("--base") + 2]
    out = args[0]
    slugs = args[1:] or sorted(d for d in os.listdir(out) if os.path.exists(os.path.join(out, d, "parity", "mismatches.txt")))
    if base: diff(base, out, slugs); return
    total = collections.Counter()
    for slug in slugs:
        kinds = line_kinds(textmap(os.path.join(out, slug, slug + ".wad")))
        c = collections.Counter()
        for row in open(os.path.join(out, slug, "parity", "mismatches.txt")):
            kind, x, y, f, why = row.rstrip("\n").split("\t")
            if kind != "invisible wall": continue
            f = float(f)
            m = re.match(r"blocked by line (\d+), floor (\S+) ceiling (\S+)", why)
            if m:
                c["line: " + kinds[int(m.group(1))]] += 1; continue
            m = re.match(r"Doom floor (\S+) ceiling (\S+)", why)
            fl, ce = float(m.group(1)), float(m.group(2))
            if fl - f <= STEP + 3 and ce - fl >= HEIGHT: c["ledge rim"] += 1
            elif ce - fl < HEIGHT: c["slope headroom"] += 1
            else: c["raised floor"] += 1
        total.update(c)
        print(f"{slug}: {sum(c.values())} " + ", ".join(f"{k} {v}" for k, v in c.most_common()))
    print(f"all: {sum(total.values())} " + ", ".join(f"{k} {v}" for k, v in total.most_common()))


if __name__ == "__main__":
    main()
