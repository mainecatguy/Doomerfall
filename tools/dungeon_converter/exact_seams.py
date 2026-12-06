"""Finds sliver seams in an exact-shape UDMF map: places where two sectors can meet without a line.

The node builder closes such gaps with minisegs between subsectors of different sectors, which UZDoom reports as
"Found hack" (renderinfo.cpp) and floods in the GL render hacks. They come from geometry that is almost, but not
exactly, shared:
  - near vertices: two distinct vertices closer than --eps;
  - T-junctions: a vertex closer than --eps to the inside of a line it is not an end of;
  - near-collinear overlaps are caught as T-junctions (an end of one line lies on the other).

usage: exact_seams.py <map.wad> [--eps 0.05] [--show 10]
"""
import argparse
import math
import re
import struct
import sys
from collections import defaultdict


def textmap(path):
    data = open(path, "rb").read()
    count, diroff = struct.unpack_from("<4xii", data, 0)
    for i in range(count):
        off, size, name = struct.unpack_from("<ii8s", data, diroff + 16 * i)
        if name.rstrip(b"\0") == b"TEXTMAP":
            return data[off:off + size].decode("latin-1")
    raise SystemExit("no TEXTMAP in " + path)


def parse(text):
    verts, lines = [], []
    for kind, body in re.findall(r"(vertex|linedef)\s*\{([^}]*)\}", text):
        fields = dict(re.findall(r"(\w+)\s*=\s*([^;]+);", body))
        if kind == "vertex":
            verts.append((float(fields["x"]), float(fields["y"])))
        else:
            lines.append((int(fields["v1"]), int(fields["v2"])))
    return verts, lines


def seams(verts, lines, eps):
    cell = max(eps * 4, 1.0)
    grid = defaultdict(list)
    for i, (x, y) in enumerate(verts):
        grid[(math.floor(x / cell), math.floor(y / cell))].append(i)
    near = []
    for i, (x, y) in enumerate(verts):
        cx, cy = math.floor(x / cell), math.floor(y / cell)
        for gx in (cx - 1, cx, cx + 1):
            for gy in (cy - 1, cy, cy + 1):
                for j in grid.get((gx, gy), ()):
                    if j > i and math.hypot(verts[j][0] - x, verts[j][1] - y) < eps:
                        near.append((i, j))
    tee = []
    for n, (a, b) in enumerate(lines):
        (ax, ay), (bx, by) = verts[a], verts[b]
        dx, dy = bx - ax, by - ay
        length2 = dx * dx + dy * dy
        if length2 < 1e-12:
            continue
        x0, x1 = math.floor((min(ax, bx) - eps) / cell), math.floor((max(ax, bx) + eps) / cell)
        y0, y1 = math.floor((min(ay, by) - eps) / cell), math.floor((max(ay, by) + eps) / cell)
        if (x1 - x0 + 1) * (y1 - y0 + 1) > 4096:  # a long diagonal: test every vertex near it the slow way
            cand = (i for i in range(len(verts)))
        else:
            cand = (i for gx in range(x0, x1 + 1) for gy in range(y0, y1 + 1) for i in grid.get((gx, gy), ()))
        for v in cand:
            if v in (a, b):
                continue
            px, py = verts[v]
            t = ((px - ax) * dx + (py - ay) * dy) / length2
            if t <= 0 or t >= 1:
                continue
            d = abs((px - ax) * dy - (py - ay) * dx) / math.sqrt(length2)
            if d < eps:
                tee.append((n, v, d, t))
    # Almost axis-aligned lines: one end a hair off the other's x or y. The node builder's partitions along that axis
    # cut them into near-degenerate slivers.
    skew = []
    for n, (a, b) in enumerate(lines):
        (ax, ay), (bx, by) = verts[a], verts[b]
        for d, along in ((abs(bx - ax), abs(by - ay)), (abs(by - ay), abs(bx - ax))):
            if 0 < d < eps and along > 1:
                skew.append((n, d))
    return near, tee, skew


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("wad")
    ap.add_argument("--eps", type=float, default=0.05)
    ap.add_argument("--show", type=int, default=10)
    args = ap.parse_args()
    verts, lines = parse(textmap(args.wad))
    near, tee, skew = seams(verts, lines, args.eps)
    print(f"SEAMS {args.wad}: vertices {len(verts)} lines {len(lines)} near-vertices {len(near)} t-junctions {len(tee)} near-axis {len(skew)} (eps {args.eps})")
    for n, d in skew[:args.show]:
        a, b = lines[n]
        print(f"  near-axis line {n} {verts[a]}-{verts[b]} off by {d:.6f}")
    for i, j in near[:args.show]:
        print(f"  near {verts[i]} {verts[j]}")
    for n, v, d, t in tee[:args.show]:
        a, b = lines[n]
        print(f"  tee vertex {v} {verts[v]} off line {n} {verts[a]}-{verts[b]} by {d:.6f}")
    return 1 if near or tee or skew else 0


if __name__ == "__main__":
    sys.exit(main())
