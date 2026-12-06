"""Frame rate, load hitch, save size and render-hack seams of one converted place, exact shape against grid.

usage: exact_perf.py <play folder> <run dir> [--group 9183] [--grid] [--mesh-view 0|1] [--seconds 20] [--timeout 90]

Paired with Daggerfall Unity through the launcher and quiet_run: the place's map as the launch map (+map DDT<id>) from a
cache in <run dir>/cache, converted first with the play folder's converter (exact: T<id>X.ddt; --grid sets
DD_GRID_SHAPE=1 and uses T<id>.ddt), since nothing in this test asks the cache for the place. Prints the probe's EXACTPERF lines (exact_perf.zs), the autosave's size and
the number of "Found hack" seams UZDoom reported (+developer 3). The private desktop is not the owner's monitor, so
frame rates compare the two shapes; they are not the absolute rate a player sees.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
HERE = Path(__file__).resolve().parent


def launch(play, run, name, args, env, tag):
    log = run / f"{tag}.log"
    saves = run / f"saves-{tag}"
    shutil.rmtree(saves, ignore_errors=True)
    saves.mkdir()
    data = play / "data"
    files = [data / "ddruntime.pk3", data / "overworld.pk3", play / "dfitems.pk3", play / "doomerfall.pk3", run / "probe.pk3"]
    uz = ["-config", str(run / "uzdoom.ini"), "-savedir", str(saves), "-dfbridgelog", str(run / f"{tag}-uz.log"),
          "-ddtowncache", str(run / "cache"), "-ddconverter", str(data / "converter" / "DungeonConverter.exe"),
          "-ddarena2", str(GAME / "DAGGER" / "ARENA2"), "-skill", "3", "-nomonsters", "+map", name, "+developer", "3",
          "+dfmesh_view", str(args.mesh_view), "+vid_fullscreen", "0", "+vid_vsync", "0", "+vid_maxfps", "0",
          "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+logfile", log.name]
    # Daggerfall Unity runs beside it (paired, as run_swim_test.py): the town cache waits for its season.
    df = ["-dfbridgelog", str(run / f"{tag}-df.log"), "-dfsynctest", str(GAME / "DAGGER"),
          "-screen-fullscreen", "0", "-screen-width", "1280", "-screen-height", "800"]
    cmd = [sys.executable, QUIET, "--timeout", str(args.timeout), "--", str(play / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
           "--uzdoom", str(play / "uzdoom" / "uzdoom.exe"), "--dfu", str(play / "dfu" / "DaggerfallUnity.exe"),
           "--iwad", str(GAME / "wads" / "DOOM2.WAD")]
    for m in files:
        cmd += ["--mod", str(m)]
    cmd += ["--uzdoom-cwd", str(run), "--log", str(run / f"{tag}-launcher.log")]
    for x in uz:
        cmd += ["--uzdoom-arg", x]
    for x in df:
        cmd += ["--dfu-arg", x]
    r = subprocess.run(cmd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    log = run / f"log-{tag}-log.txt"  # where this build writes +logfile <tag>.log
    text = log.read_text(errors="replace") if log.exists() else ""
    autos = sorted(saves.glob("*.zds"))
    return r.returncode, text, autos


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("play", type=Path)
    ap.add_argument("run", type=Path)
    ap.add_argument("--group", type=int, default=9183)
    ap.add_argument("--grid", action="store_true")
    ap.add_argument("--mesh-view", type=int, default=1)
    ap.add_argument("--seconds", type=int, default=20)
    ap.add_argument("--timeout", type=int, default=90)
    args = ap.parse_args()
    run = args.run.resolve()
    run.mkdir(parents=True, exist_ok=True)
    (run / "cache").mkdir(exist_ok=True)
    name = f"DDT{args.group:05d}"
    zs = (HERE / "exact_perf.zs").read_text().replace("@MAP@", name).replace("@SECONDS@", str(args.seconds))
    with zipfile.ZipFile(run / "probe.pk3", "w") as z:
        z.writestr("zscript/probe.zs", zs)
        z.writestr("ZSCRIPT.txt", 'version "4.14"\n#include "zscript/probe.zs"\n')
        z.writestr("MAPINFO.txt", 'gameinfo { AddEventHandlers = "DDExactPerf" }\n')
    env = dict(os.environ, DD_GRID_SHAPE="1" if args.grid else "0")
    env.pop("DD_EXACT_SHAPE", None)
    shape = "grid" if args.grid else "exact"
    ddt = run / "cache" / f"T{args.group:05d}{'' if args.grid else 'X'}.ddt"
    if not ddt.exists():  # nothing in this test asks the cache for the place, so convert it as the cache would
        conv = run / f"convert-{shape}"
        with open(run / f"convert-{shape}.log", "w") as log:
            subprocess.check_call([str(args.play / "data" / "converter" / "DungeonConverter.exe"), "--group", str(args.group), "--ddt", str(ddt),
                                   "--out", str(conv), "--arena2", str(GAME / "DAGGER" / "ARENA2")], env=env, stdout=log, stderr=subprocess.STDOUT)
    for tag in ["measure"]:
        code, text, autos = launch(args.play.resolve(), run, name, args, env, f"{shape}-mv{args.mesh_view}-{tag}")
        hacks = len(re.findall(r"Found hack", text))
        fatal = [l for l in text.splitlines() if re.search(r"FATAL|Script error|VM abort|crash|exception", l, re.I)]
        print(f"EXACTPERF-RUN {shape} mesh_view {args.mesh_view} pass {tag} exit {code} found_hack {hacks} ddt {ddt.stat().st_size if ddt.exists() else -1}")
        for l in text.splitlines():
            if "EXACTPERF" in l or "DDTCONV" in l or "BSP generation" in l:
                print("  " + l.strip())
        for l in fatal[:5]:
            print("  FATAL? " + l.strip())
        for a in autos:
            print(f"  save {a.name} {a.stat().st_size}")
        if "EXACTPERF done" not in text:
            print("  the probe did not finish")
    return 0


if __name__ == "__main__":
    sys.exit(main())
