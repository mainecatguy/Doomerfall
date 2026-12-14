"""Why Doom's map is solid where Daggerfall has open air: sorts exact_parity.py's invisible walls (test tool).

Usage: python dungeon_air.py <DungeonConverter.dll> <parity out dir> [--exe uzdoom.exe] [--reuse] [dungeon slug ...]
For every invisible-wall sample in <out>/<slug>/parity/mismatches.txt it compares Doom's map with Daggerfall's model,
with no body at all, at a 5 x 5 grid over Doom's box (half-width 10.5) and on both sides of every line crossing the box
(at the line's point nearest the centre, 0.5 into each side, which is where Doom's collision reads a line's sectors):
  Doom side        column_probe/ in UZDoom: the sector's floor and ceiling at the point, and every solid 3D floor.
  Daggerfall side  the converter's own model columns (--exact-measure columns:@file).
In the body's band (24.5 to 55.5 above the sample's floor) a point is "Doom solid" if Doom's floor is above the band's
bottom, its ceiling below the band's top, a solid 3D floor crosses the band, or it is behind a one-sided line. Classes:
  map: <what>          some Doom-solid point is open air through the whole band in Daggerfall's model. A map difference.
                       <what>: floor, ceiling, slab (3D floor), one-sided (outside the map).
  map: headroom <what> no Doom-solid point, but the room between the highest floor and the lowest ceiling under the box
                       is under the body's height in Doom and not in Daggerfall's model.
  box headroom, same in the model   the same room is under the body's height in both: Doom's box stands on the highest
                       floor under it (a slope or a rise within the step) and meets the ceiling; Daggerfall's round-
                       bottomed body stands at its centre. Body rule, the map is faithful.
  model solid          every Doom-solid point is solid in Daggerfall's model too, and at one of them a model face lies
                       inside the band (the square box meets real faces the round capsule misses: body shape).
  model open edge      every Doom-solid point is solid in the model only because the model has no face there at all
                       at the body's height: the model ends with no wall (exact_parity.py's "open edge", missed by its
                       8-point test). Doom's wall stands where Daggerfall's player would walk off the model.
  line: <kind>         blocking flag or 3D midtex, with no solid point.
  unexplained          none of these.
Writes <out>/<slug>/air/samples.txt (one line per sample, with the point that decided it) and prints the counts.
"""
import collections
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "dungeon_converter"))
from exact_parity import DEFAULT, IWAD, QUIET  # noqa: E402
from parity_causes import line_kinds, textmap  # noqa: E402

UZDOOM = r"D:\dev\DoomDaggerfall-build\uzdoom\Release\uzdoom.exe"
R, STEP, HEIGHT, TOL = 10.5, 24, 56, 0.5
GRID = [(i * R / 2, j * R / 2) for j in range(-2, 3) for i in range(-2, 3)]
REUSE = False


def parse_col(p):
    """sector floor ceiling [bottom top control]... -> (sector, floor, ceiling, slabs)"""
    return int(p[0]), float(p[1]), float(p[2]), [(float(p[i]), float(p[i + 1]), int(p[i + 2])) for i in range(3, len(p) - 2, 3)]


def doom_probe(wad, work, walls):
    """Per sample: list of (x, y, label, doom column or None for outside the map)."""
    os.makedirs(os.path.join(work, "lumps"), exist_ok=True)
    grid = [(x + dx, y + dy) for x, y, f, _ in walls for dx, dy in GRID]
    with open(os.path.join(work, "lumps", "DFXCOLUMN"), "w", newline="\n") as f:
        f.write("".join(f"Q {x:.3f} {y:.3f}\n" for x, y in grid) + "".join(f"B {x:.3f} {y:.3f} {R}\n" for x, y, _, _ in walls))
    with open(os.path.join(work, "doom.ini"), "w", newline="\n") as f:
        f.write("[GlobalSettings]\nqueryiwad=false\nvid_fullscreen=false\nwin_maximized=false\n")
    count = len(grid) + len(walls)
    tics = count // 4000 + 140
    with open(os.path.join(work, "run.cfg"), "w", newline="\n") as f:
        f.write(f"wait {tics}; quit\n")
    keep = os.path.join(work, "doom_columns.txt")
    text = open(keep).read() if os.path.exists(keep) else ""
    if not (REUSE and f"DFXSTART {count}\n" in text):
        cmd = [sys.executable, QUIET, "--timeout", str(max(45, tics // 35 + 40)), "--cwd", work, "--", UZDOOM, "-iwad", IWAD,
               "-file", wad, os.path.join(HERE, "column_probe"), os.path.join(work, "lumps"), "-config", os.path.join(work, "doom.ini"),
               "-nomonsters", "-skill", "3", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0",
               "+map", "MAP01", "+exec", "run.cfg"]
        qr = subprocess.run(cmd, capture_output=True, text=True)
        text = qr.stdout  # quiet_run relays the console
        if "DFXDONE" not in text:
            raise SystemExit(f"UZDoom did not finish the column queries\n{(qr.stdout + qr.stderr)[-1500:]}")
        with open(keep, "w") as f: f.write("\n".join(l for l in text.splitlines() if l.startswith(("DFXC ", "DFXS ", "DFXSTART"))) + "\n")
    probes = [[] for _ in walls]
    for line in text.splitlines():
        p = line.split()
        if line.startswith("DFXC "):
            n = int(p[1]); k, g = divmod(n, len(GRID))
            probes[k].append((grid[n][0], grid[n][1], "grid", parse_col(p[2:])))
        elif line.startswith("DFXS "):
            k, ln, side, px, py = int(p[1]) - len(grid), int(p[2]), int(p[3]), float(p[4]), float(p[5])
            col = None if p[6] == "-1" else parse_col(p[6:])  # behind a one-sided line: outside Doom's map
            probes[k].append((px, py, f"line {ln} {'front' if side == 0 else 'back' if col else 'outside'}", col))
    return probes


def df_columns(dll, name, work, points):
    path = os.path.join(work, "points.txt")
    with open(path, "w", newline="\n") as f:
        f.write("".join(f"{x:.3f},{y:.3f}\n" for x, y in points))
    res = subprocess.run(["dotnet", dll, name, "--out", work, "--exact-shape", "--exact-measure", "columns:@" + path],
                         capture_output=True, text=True)
    rows = [l.split()[3:] for l in res.stdout.splitlines() if l.startswith("COL ")]
    if len(rows) != len(points):
        raise SystemExit(f"converter gave {len(rows)} columns for {len(points)} points\n{res.stdout[-800:]}{res.stderr[-800:]}")
    return [[tuple(map(float, a.split(":"))) for a in r] for r in rows]


def doom_solid(col, lo, hi):
    if col is None: return "one-sided (outside the map)"
    sec, fl, ce, slabs = col
    if fl > lo: return f"floor {fl:.1f} (sector {sec})"
    if ce < hi: return f"ceiling {ce:.1f} (sector {sec})"
    for b, t, model in slabs:
        if b < hi and t > lo: return f"slab {b:.1f}..{t:.1f} (sector {sec}, control {model})"
    return None


def doom_gap(col, z):
    """Doom's air at height z at one point (floor, ceiling), or None if solid there."""
    if col is None: return None
    sec, fl, ce, slabs = col
    if not fl <= z <= ce: return None
    for b, t, _ in slabs:
        if b <= z <= t: return None
        if t < z: fl = max(fl, t)
        elif b > z: ce = min(ce, b)
    return fl, ce


def main():
    global UZDOOM, REUSE
    args = sys.argv[1:]
    REUSE = "--reuse" in args  # keep UZDoom's answers from the last run when the sample count matches
    args = [a for a in args if a != "--reuse"]
    if "--exe" in args:
        UZDOOM = args[args.index("--exe") + 1]; del args[args.index("--exe"):args.index("--exe") + 2]
    dll, out = args[0], os.path.abspath(args[1])
    names = {re.sub(r"[^a-z0-9]", "", n.lower()): n for n in DEFAULT}
    slugs = args[2:] or [s for s in names if os.path.exists(os.path.join(out, s, "parity", "mismatches.txt"))]
    total = collections.Counter()
    for slug in slugs:
        rows = [r.rstrip("\n").split("\t") for r in open(os.path.join(out, slug, "parity", "mismatches.txt"))]
        walls = [(float(r[1]), float(r[2]), float(r[3]), r[4]) for r in rows if r[0] == "invisible wall"]
        work = os.path.join(out, slug, "air")
        os.makedirs(work, exist_ok=True)
        if not walls: print(f"{slug}: 0"); continue
        wad = os.path.join(out, slug, slug + ".wad")
        probes = doom_probe(wad, work, walls)
        flat = [(p[0], p[1]) for ps in probes for p in ps]
        df = df_columns(dll, names.get(slug, slug), work, flat)
        kinds = line_kinds(textmap(wad))
        c = collections.Counter()
        out_lines = []
        at = 0
        for k, (x, y, f, why) in enumerate(walls):
            ps = [(p[0], p[1], p[2], p[3], df[at + i]) for i, p in enumerate(probes[k])]
            at += len(probes[k])
            lo, hi = f + STEP + TOL, f + HEIGHT - TOL
            first, anysolid, void = None, None, True
            for px, py, label, dcol, fcol in ps:
                what = doom_solid(dcol, lo, hi)
                if not what: continue
                face = any(lo < a < hi or lo < b < hi for a, b in fcol)  # a model face inside the band here
                if face or not anysolid: anysolid = (px, py, label, what, fcol)
                void = void and not face
                if any(a <= lo and b >= hi for a, b in fcol):
                    first = (px, py, label, what, fcol); break
            # The gap each side has at each point just above the step, over the whole box: Doom's box stands on the
            # highest floor under it and meets the lowest ceiling over it.
            z0 = f + STEP + 1
            dg = [doom_gap(p[3], z0) for p in ps]
            fg = [next(((a, b) for a, b in p[4] if a <= z0 <= b), None) for p in ps]
            room = lambda gaps: (min(g[1] for g in gaps if g) - max(g[0] for g in gaps if g)) if any(gaps) else 0
            droom, froom = room(dg), room(fg)
            pairs = [(i, d, e) for i, (d, e) in enumerate(zip(dg, fg)) if d and e]
            worst = max([(abs(d[0] - e[0]), "floor", i, d[0], e[0]) for i, d, e in pairs]
                        + [(abs(d[1] - e[1]), "ceiling", i, d[1], e[1]) for i, d, e in pairs], default=None)
            m = re.match(r"blocked by line (\d+)", why)
            line = kinds[int(m.group(1))] if m else None
            if first:
                kind = "map: " + first[3].split()[0]
                detail = f"at {first[0]:.1f},{first[1]:.1f} ({first[2]}) Doom {first[3]}; Daggerfall air " + " ".join(f"{a:.1f}:{b:.1f}" for a, b in first[4])
            elif anysolid:
                kind = "model open edge" if void else "model solid"
                detail = f"at {anysolid[0]:.1f},{anysolid[1]:.1f} ({anysolid[2]}) Doom {anysolid[3]}; Daggerfall air " + " ".join(f"{a:.1f}:{b:.1f}" for a, b in anysolid[4])
            elif line in ("blocking flag", "3D midtex (one-level wall)"): kind, detail = "line: " + line, ""
            elif droom < HEIGHT - TOL and froom < HEIGHT - TOL:
                kind, detail = "box headroom, same in the model", f"room under the box: Doom {droom:.1f}, Daggerfall {froom:.1f}"
            elif droom < HEIGHT - TOL:
                kind = "map: headroom " + (worst[1] if worst else "?")
                detail = f"room under the box: Doom {droom:.1f}, Daggerfall {froom:.1f}" + (
                    f"; largest difference at {ps[worst[2]][0]:.1f},{ps[worst[2]][1]:.1f} ({ps[worst[2]][2]}): Doom {worst[1]} {worst[3]:.1f}, Daggerfall {worst[4]:.1f}" if worst else "")
            else: kind, detail = "unexplained", f"room under the box: Doom {droom:.1f}, Daggerfall {froom:.1f}"
            c[kind] += 1
            out_lines.append(f"{kind}\t{x:.1f}\t{y:.1f}\t{f:.1f}\t{why}\t{detail}")
        with open(os.path.join(work, "samples.txt"), "w") as fo: fo.write("\n".join(out_lines) + "\n")
        total.update(c)
        print(f"{slug}: {len(walls)} " + ", ".join(f"{k} {v}" for k, v in c.most_common()), flush=True)
    print(f"all: {sum(total.values())} " + ", ".join(f"{k} {v}" for k, v in total.most_common()))


if __name__ == "__main__":
    main()
