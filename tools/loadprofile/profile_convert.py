"""Stage timings of the runtime converter, for the load-time profile (work/notes/20261128-092351.md).

Usage: profile_convert.py --converter EXE --out DIR [--repeat 3] [--quad-converter EXE] CASE ...
CASE is one of
  dungeon:<map id>            the runtime dungeon path the game runs at a door (--group, two child processes)
  dungeon:<map id>:cell8      the map step alone with --cell 8 (the mesh step does not depend on the grid)
  dungeon:<map id>:cell12     the map step alone at the default grid, to compare with cell8 and quad
  dungeon:<map id>:quad       the map step alone with --grid quad --cell 12 (needs --quad-converter, a build of
                              agent/collisionshape-20261128-074035 with this profiler added)
  city:<group>[:raster4]      a town group as the game converts it (--group --ddt), optionally at --raster 4
The converter must be built with tools/dungeon_converter/Profile.cs; DD_PROFILE makes it log stage marks to a file.
Prints a median time per stage for each case and writes <out>/profile.tsv. Nothing opens a window.
"""
import argparse
import os
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path

ARENA2 = r"D:\dev\DoomDaggerfall\GameResources\DAGGER\ARENA2"
DUNGEON_GROUP = 30000000


def run_once(cmd, prof, work):
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    if prof.exists():
        prof.unlink()
    env = dict(os.environ, DD_PROFILE=str(prof))
    t = time.perf_counter()
    r = subprocess.run(cmd, env=env, capture_output=True, text=True, errors="replace", stdin=subprocess.DEVNULL)
    wall = (time.perf_counter() - t) * 1000
    if r.returncode not in (0, 1):  # the mesh step exits 1 for a missing model, as the game accepts
        sys.exit(f"failed ({r.returncode}): {' '.join(map(str, cmd))}\n{(r.stdout + r.stderr)[-600:]}")
    stages, seen = {}, {}
    for line in prof.read_text().splitlines():
        pid, stage, delta, _, cpu = line.split()
        # Child processes of the runtime dungeon path have their own pid; name their stages by step.
        step = seen.setdefault(pid, len(seen))
        key = stage if step == 0 or stage.startswith("rt-") else f"{['', 'map', 'mesh'][min(step, 2)]}:{stage}"
        old = stages.get(key, (0.0, 0.0))
        stages[key] = (old[0] + float(delta), old[1] + float(cpu))
    stages["wall"] = (wall, 0.0)
    return stages


def case_command(case, args, work):
    kind, ident, *variant = case.split(":")
    variant = variant[0] if variant else ""
    exe = args.converter
    if kind == "dungeon":
        map_id = int(ident)
        if not variant:
            group = DUNGEON_GROUP + (map_id & 0xFFFFF)
            return [exe, "--group", str(group), "--ddt", str(work / "out.ddt"), "--out", str(work), "--arena2", ARENA2]
        extra = {"cell8": ["--cell", "8"], "cell12": [], "quad": ["--grid", "quad", "--cell", "12"]}[variant]
        if variant == "quad":
            if not args.quad_converter:
                sys.exit("quad needs --quad-converter")
            exe = args.quad_converter
        return [exe, f"#{map_id}", "--out", str(work), "--arena2", ARENA2, "--map-name", "DDS00001"] + extra
    if kind == "city":
        extra = ["--raster", "4"] if variant == "raster4" else []
        return [exe, "--group", ident, "--ddt", str(work / "out.ddt"), "--out", str(work), "--arena2", ARENA2] + extra
    sys.exit("unknown case " + case)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--converter", required=True)
    ap.add_argument("--quad-converter")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--repeat", type=int, default=3)
    ap.add_argument("cases", nargs="+")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    rows = []
    for case in args.cases:
        safe = case.replace(":", "_")
        work, prof = args.out / safe, args.out / (safe + ".prof")
        runs = [run_once(case_command(case, args, work), prof, work) for _ in range(args.repeat)]
        keys = list(dict.fromkeys(k for r in runs for k in r))
        print(f"\n{case} (median of {args.repeat})")
        print(f"  {'stage':40s} {'wall ms':>9s} {'cpu ms':>9s}   wall per run")
        for k in keys:
            vals = [r.get(k, (0.0, 0.0)) for r in runs]
            med, cpu = statistics.median(v[0] for v in vals), statistics.median(v[1] for v in vals)
            print(f"  {k:40s} {med:9.1f} {cpu:9.1f}   {' '.join(f'{v[0]:.0f}' for v in vals)}")
            rows.append(f"{case}\t{k}\t{med:.1f}\t{cpu:.1f}\t{','.join(f'{v[0]:.0f}' for v in vals)}")
    (args.out / "profile.tsv").write_text("case\tstage\tmedian_wall_ms\tmedian_cpu_ms\truns_wall_ms\n" + "\n".join(rows) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
