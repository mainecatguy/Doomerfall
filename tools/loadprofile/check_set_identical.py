"""Compares two converter builds' output on the dungeon test set and on towns (load-time fixes, run 20261128-142849).

Usage: check_set_identical.py --old EXE --new EXE --out DIR [--jobs 4] [--towns 9183,9183:4,552] [--no-dungeons]
Each dungeon of fidelity_set.txt is converted twice: as a normal conversion ("#<id>": wad, points and stats must match,
apart from the stats' own run time) and as the game converts it at a door (--group: out.ddt must be byte-identical; the
new build must not leave a stats report or water probes there). A town is <group>[:raster] and its out.ddt must match.
Nothing opens a window. Exits 1 on any difference.
"""
import argparse
import concurrent.futures
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ARENA2 = r"D:\dev\DoomDaggerfall\GameResources\DAGGER\ARENA2"


def convert(exe, args, out):
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    cmd = [exe] + [a.replace("{out}", str(out)) for a in args] + ["--out", str(out), "--arena2", ARENA2]
    r = subprocess.run(cmd, capture_output=True, stdin=subprocess.DEVNULL)
    files = {}
    for p in out.iterdir():
        if p.suffix in (".wad", ".ddt") or p.name.endswith(".points.txt") or p.name == "DFWPROBE.txt":
            files[p.name] = p.read_bytes()
        elif p.name.endswith(".stats.txt"):
            files[p.name] = re.sub(rb"(?m)^convert time .*$", b"", p.read_bytes())
    return r.returncode, files


def compare(label, args, opts, runtime):
    safe = re.sub(r"\W", "_", label)
    old_code, old = convert(opts.old, args, opts.out / "old" / safe)
    new_code, new = convert(opts.new, args, opts.out / "new" / safe)
    problems = []
    if runtime:
        skipped = [n for n in old if n.endswith(".stats.txt") or n == "DFWPROBE.txt"]
        problems += [f"{n} still written" for n in skipped if n in new]
        for n in skipped:
            del old[n]
    if old_code != new_code:
        problems.append(f"exit {old_code} vs {new_code}")
    problems += [f"{n} differs" for n in sorted(set(old) | set(new)) if old.get(n) != new.get(n)]
    if not old:
        problems.append("no output")
    ok = not problems
    print(f"{'SAME' if ok else 'DIFFERENT'} {label}: exit {new_code}, {len(new)} files {'; '.join(problems)}", flush=True)
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--old", required=True)
    ap.add_argument("--new", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--towns", default="")
    ap.add_argument("--no-dungeons", action="store_true")
    opts = ap.parse_args()
    cases = []
    if not opts.no_dungeons:
        text = (REPO / "tools" / "dungeon_converter" / "fidelity_set.txt").read_text()
        for map_id in re.findall(r"(?m)^#(\d+)\t", text):
            group = 30000000 + (int(map_id) & 0xFFFFF)
            cases.append((f"map {map_id}", [f"#{map_id}", "--map-name", "DDS00001"], False))
            cases.append((f"door {map_id}", ["--group", str(group), "--ddt", "{out}\\out.ddt"], True))
    for town in filter(None, opts.towns.split(",")):
        group, _, raster = town.partition(":")
        extra = ["--raster", raster] if raster else []
        cases.append((f"town {town}", ["--group", group, "--ddt", "{out}\\out.ddt"] + extra, False))
    with concurrent.futures.ThreadPoolExecutor(opts.jobs) as pool:
        results = list(pool.map(lambda c: compare(c[0], c[1], opts, c[2]), cases))
    print(f"{sum(results)} of {len(results)} same")
    return 0 if all(results) and results else 1


if __name__ == "__main__":
    sys.exit(main())
