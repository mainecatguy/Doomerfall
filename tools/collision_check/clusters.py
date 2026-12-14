"""Groups exact_parity.py mismatches into connected problems, ranks them, and draws a top-down picture of each.

Usage: python tools/collision_check/clusters.py <parity work dir> <out dir> [--top 8] [--pitch 8]

<parity work dir> is one place's folder written by exact_parity.py (holds parity/mismatches.txt and the converted WAD).
Samples of one kind are joined when they are neighbours on the sample grid (8 units) and their floors are within 24
units (one step). Each problem gets: kind, centre, plan size, floor, sample count (area = count * pitch^2) and a
picture: Doom's collision lines (grey: two-sided, white: one-sided wall) with the problem's samples (red: invisible
wall, blue: missing geometry, orange: missing floor) and other mismatches nearby dimmed. Writes problems.tsv.
Pictures are derived from game data: keep them outside the repo.
"""
import argparse
import glob
import os
import sys
from collections import defaultdict

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dungeon_converter"))
from sector_view import parse, read_textmap  # noqa: E402

COLOURS = {"invisible wall": (230, 50, 50), "missing geometry": (60, 120, 255), "missing floor": (255, 160, 0)}
KINDS = tuple(COLOURS)


def find_wad(work):
    for pattern in ("exact/*.wad", "DDS*.wad", "*.wad"):
        found = [p for p in glob.glob(os.path.join(work, pattern)) if not os.path.basename(p).startswith("g.")]
        if found:
            return max(found, key=os.path.getsize)
    return None


def load(work):
    rows = []
    for line in open(os.path.join(work, "parity", "mismatches.txt")):
        p = line.rstrip("\n").split("\t")
        if len(p) >= 4 and p[0] in KINDS:
            rows.append((p[0], float(p[1]), float(p[2]), float(p[3]), p[4] if len(p) > 4 else ""))
    return rows


def cluster(rows, pitch):
    """Connected components per kind over the sample grid, with floors within a step."""
    out = []
    for kind in KINDS:
        pts = [r for r in rows if r[0] == kind]
        cell = defaultdict(list)
        for i, r in enumerate(pts):
            cell[(round(r[1] / pitch), round(r[2] / pitch))].append(i)
        seen = [False] * len(pts)
        for i in range(len(pts)):
            if seen[i]:
                continue
            seen[i], stack, members = True, [i], []
            while stack:
                j = stack.pop()
                members.append(j)
                cx, cy = round(pts[j][1] / pitch), round(pts[j][2] / pitch)
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        for k in cell.get((cx + dx, cy + dy), ()):
                            if not seen[k] and abs(pts[k][3] - pts[j][3]) <= 24:
                                seen[k] = True
                                stack.append(k)
            out.append((kind, [pts[m] for m in members]))
    out.sort(key=lambda c: -len(c[1]))
    return out


def draw(wad_map, problem, others, path, label):
    kind, pts = problem
    xs, ys = [p[1] for p in pts], [p[2] for p in pts]
    pad = 256
    x0, x1, y0, y1 = min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad
    span = max(x1 - x0, y1 - y0)
    scale = min(1.0, 900.0 / span)
    w, h = int((x1 - x0) * scale) + 1, int((y1 - y0) * scale) + 1
    img = Image.new("RGB", (w, h + 40), (14, 14, 20))
    d = ImageDraw.Draw(img)
    px = lambda x, y: ((x - x0) * scale, h - (y - y0) * scale)  # noqa: E731
    verts, lines = wad_map
    for l in lines:
        a, b = verts[int(l["v1"])], verts[int(l["v2"])]
        if max(a[0], b[0]) < x0 or min(a[0], b[0]) > x1 or max(a[1], b[1]) < y0 or min(a[1], b[1]) > y1:
            continue
        d.line([px(*a), px(*b)], fill=(235, 235, 235) if l.get("_block") else (80, 80, 95), width=2 if l.get("_block") else 1)
    for o in others:
        if x0 <= o[1] <= x1 and y0 <= o[2] <= y1:
            c = COLOURS[o[0]]
            q = px(o[1], o[2])
            d.point(q, fill=(c[0] // 3, c[1] // 3, c[2] // 3))
    c = COLOURS[kind]
    r = max(1, pitch_px := 8 * scale / 2)
    for p in pts:
        q = px(p[1], p[2])
        d.rectangle([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=c)
    d.text((6, h + 4), label, fill=(240, 240, 240))
    d.text((6, h + 22), f"{span:.0f} units across; white: Doom line that blocks walking, grey: walkable line (3D floors not shown)", fill=(160, 160, 160))
    img.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("work")
    ap.add_argument("out")
    ap.add_argument("--top", type=int, default=8)
    ap.add_argument("--pitch", type=float, default=8)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    rows = load(a.work)
    problems = cluster(rows, a.pitch)
    wad = find_wad(a.work)
    m = parse(read_textmap(wad)) if wad else None
    wad_map = ([], [])
    if m:
        # A line blocks walking when it is one-sided, flagged blocking, a rise of more than a step, or the opening
        # between the two sectors is lower than the body (56). 3D floors are not counted, so a white line is a sure wall
        # and a grey one may still block through a 3D floor.
        sides = [int(s["sector"]) for s in m["sidedef"]]
        sec = m["sector"]
        for l in m["linedef"]:
            if "sideback" not in l or l.get("blocking") == "true" or l.get("blockplayers") == "true":
                l["_block"] = True
                continue
            f, b = sec[sides[int(l["sidefront"])]], sec[sides[int(l["sideback"])]]
            ff, bf = f.get("heightfloor", 0), b.get("heightfloor", 0)
            gap = min(f.get("heightceiling", 0), b.get("heightceiling", 0)) - max(ff, bf)
            l["_block"] = abs(ff - bf) > 24 or gap < 56
        wad_map = ([(v["x"], v["y"]) for v in m["vertex"]], m["linedef"])
    place = os.path.basename(os.path.normpath(a.work))
    with open(os.path.join(a.out, "problems.tsv"), "w") as f:
        f.write("rank\tkind\tcentre_x\tcentre_y\tfloor\twidth\tdepth\tsamples\tarea\texample\tpicture\n")
        for n, (kind, pts) in enumerate(problems[:max(a.top, 40)], 1):
            xs, ys, fs = [p[1] for p in pts], [p[2] for p in pts], [p[3] for p in pts]
            cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
            pic = ""
            if n <= a.top:
                pic = os.path.join(a.out, f"{place}-{n:02d}.png")
                label = f"{place} #{n}: {kind}, {len(pts)} samples at {cx:.0f},{cy:.0f} floor {min(fs):.0f}..{max(fs):.0f}"
                draw(wad_map, (kind, pts), rows, pic, label)
            f.write(f"{n}\t{kind}\t{cx:.0f}\t{cy:.0f}\t{min(fs):.0f}..{max(fs):.0f}\t{max(xs) - min(xs) + a.pitch:.0f}\t"
                    f"{max(ys) - min(ys) + a.pitch:.0f}\t{len(pts)}\t{len(pts) * a.pitch * a.pitch:.0f}\t{pts[0][4]}\t{pic}\n")
    print(f"{place}: {len(rows)} mismatched samples in {len(problems)} problems; wad {wad}")


if __name__ == "__main__":
    main()
