"""Paired test of Coven-type locations (witches' covens) with both real games, on quiet_run's private desktop.

usage: coven_site.py --kit DIR --cache DIR --out DIR GROUP ...
A Coven-type location has no dungeon and no buildings in Daggerfall (coven_doors.py), so there is no door: the witches
stand outside. Each run starts Doom in the group's town map (the town file must be in --cache, for example from
coven_doors.py's --out), presses Use on the two nearest shown NPCs (site_harness.zs), and Daggerfall Unity's
-dftalktest reports each window. Passes when Daggerfall opens its witches' coven window for a witch and both games are
at the coven: Daggerfall's player is in the coven's map pixel and Doom is in that group's map.
--kit is an installed play folder (launcher, uzdoom, dfu, doomerfall.pk3, doomerfall-drla.pk3, dfitems.pk3, data/).
"""
import argparse
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
DUNGEON = ("ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3")
FATAL = ("DIED WITH FATAL", "errors while parsing", "VM execution aborted", "Execution could not continue", "Unable to open map")

sys.path.insert(0, str(HERE.parents[0] / "area_level"))
import dfdata  # noqa: E402


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def run(args, group, site):
    runs = args.out / f"site-{group}"
    shutil.rmtree(runs, ignore_errors=True)
    (runs / "saves").mkdir(parents=True)
    harness = runs / "harness.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", (HERE / "site_harness.zs").read_text())
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "CSHarness" }\n')
    k = args.kit
    command = [str(k / "doomerfall-launcher.exe"), "--minimized", "--nodraw", "--uzdoom", str(args.uzdoom or k / "uzdoom" / "uzdoom.exe"),
               "--dfu", str((args.dfu or k / "dfu") / "DaggerfallUnity.exe"), "--iwad", str(GAME / "wads" / "DOOM2.WAD"),
               "--uzdoom-cwd", str(runs), "--log", str(runs / "launcher.log")]
    for mod in [MODS / n for n in DRLA] + [k / "data" / n for n in DUNGEON] + [k / "dfitems.pk3", k / "doomerfall.pk3", k / "doomerfall-drla.pk3", harness]:
        command += ["--mod", str(mod)]
    uz = ["-config", str(runs / "uzdoom.ini"), "-savedir", str(runs / "saves"), "-dfbridgelog", str(runs / "uz.log"), "-skill", "3",
          "-ddtowncache", str(args.cache), "-ddconverter", str(k / "data" / "converter" / "DungeonConverter.exe"),
          "-ddarena2", str(GAME / "DAGGER" / "ARENA2"), "+vid_fullscreen", "0", "+map", f"DDT{group:05d}",
          "-noactivate", "-nosound", "-noautoload", "+logfile", "console", "+wipetype", "0",
          "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0"]
    df = ["-dfbridgelog", str(runs / "df.log"), "-dfsynctest", str(GAME / "DAGGER"), "-screen-fullscreen", "0",
          "-dfmute", "-dftalktest", "-screen-width", "640", "-screen-height", "360"] + args.dfu_flag
    for arg in uz:
        command += ["--uzdoom-arg", arg]
    for arg in df:
        command += ["--dfu-arg", arg]
    timeout = 90
    proc = subprocess.Popen([sys.executable, QUIET, "--timeout", str(timeout), "--"] + command,
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    console = runs / "log-console.txt"
    reason, end = "timeout", time.time() + timeout + 3
    while time.time() < end and proc.poll() is None:
        time.sleep(0.25)
        body = read(console)
        if "CSDONE" in body:
            reason = "finished"
            time.sleep(1)
            break
        if any(f in body for f in FATAL):
            reason = "fatal"
            break
    if proc.poll() is None:
        subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc.wait()
    body, dft = read(console), read(runs / "df.log")
    for line in body.splitlines():
        if line.startswith("CS") or any(f in line for f in FATAL):
            print("   ", line[:190])
    for line in dft.splitlines():
        if "talktest:" in line:
            print("   ", line[:220])
    witch = "talktest: window DaggerfallWitchesCovenPopupWindow" in dft
    # Daggerfall's player position (classic world units, 32768 per map pixel) as the sync reports it.
    gps = re.findall(r"gps[ =](\d+),(\d+)", dft)
    pixel = (int(gps[-1][0]) // 32768, 499 - int(gps[-1][1]) // 32768) if gps else None
    doom_map = f"CSLIST DDT{group:05d}" in body
    ok = reason == "finished" and witch and doom_map and pixel == (site["x"], site["y"])
    print(f"{'PASS' if ok else 'FAIL'} group {group} {site['region_name']}/{site['name']}: stopped {reason}, witches' coven window {witch}, "
          f"Doom in DDT{group:05d} {doom_map}, Daggerfall map pixel {pixel} (coven {site['x']},{site['y']})")
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kit", type=Path, required=True)
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--uzdoom", type=Path, help="a uzdoom.exe to use instead of the kit's")
    ap.add_argument("--dfu", type=Path, help="a Daggerfall Unity folder to use instead of the kit's dfu")
    ap.add_argument("--dfu-flag", action="append", default=[], help="one more Daggerfall argument (repeatable), such as -dfnpcreport")
    ap.add_argument("groups", nargs="+", type=int)
    args = ap.parse_args()
    groups_tsv = (args.kit / "data" / "ddruntime.groups.tsv").read_text(errors="replace").splitlines()
    covens = {f"{l['region_name']}/{l['name']}": l for l in dfdata.read_locations(str(GAME / "DAGGER" / "ARENA2")) if l["ltype_name"] == "Coven"}
    results = []
    for group in args.groups:
        row = next((l.split("\t") for l in groups_tsv if l.startswith(f"{group}\t")), None)
        site = row and next((covens[m] for m in covens if m + " Coven " in row[3]), None)
        if not site:
            sys.exit(f"group {group} holds no Coven-type location")
        results.append(run(args, group, site))
    print(f"{sum(results)}/{len(results)} passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
