"""Does the player start every converted dungeon standing in open air, with room for the body, and able to walk?

Usage: python start_check.py --out <dir outside the repo> --uzdoom <exe> [--timeout 40] [--jobs 4] [--baseline] [--reuse]
                              (--entrances | --all | "#<map id>" | "<name>" ...)
--entrances  a quick sample: one dungeon per distinct entrance block, plus the 14 main story dungeons (about 3 minutes).
             The start also depends on the grid origin and on actors near it, so this is not a full check.
--all        every location with a dungeon (the full check, about an hour with --jobs 8).
--baseline   leaves out DFStartPlace (door_objects.zs), to see what the map thing alone gives.
Each dungeon is converted as the game converts it (--runtime-dungeon, grid path) and loaded in UZDoom with
door_objects.zs, which places the player (DFStartPlace) and logs any correction or safety-net move, and
start_check/zscript.zs, which tests the result two tics in. Doom runs on quiet_run.py's private desktop with a private
config. Writes <out>/start_check.txt; exits 1 if any dungeon fails.
"""
import argparse
import concurrent.futures
import os
import re
import subprocess
import sys
import time
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM2.WAD"
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
MAIN_STORY = {187853213, 630439035, 1291010263, 6634853, 19021260, 728811286, 701948302, 83032363, 1001, 207828842,
              9570447, 2352284, 336619236, 43196334}  # Program.cs MainStoryIds


def converter(*args):
    return subprocess.run(["dotnet", "run", "-c", "Release", "-v", "q", "--no-build", "--project",
                           os.path.join(HERE, "DungeonConverter.csproj"), "--"] + list(args),
                          capture_output=True, text=True, errors="replace")


def dungeon_list(every):
    out = converter("--list-main", "--list-all").stdout
    rows = re.findall(r"^MAIN (\d+) (.+?) hasDungeon=True blocks=\d+ entrance=(\S+)", out, re.M)
    if every:
        return [("#" + i, name) for i, name, _ in rows]
    chosen, seen = [], set()
    for i, name, block in rows:
        if int(i) in MAIN_STORY or block not in seen:
            chosen.append(("#" + i, name))
            seen.add(block)
    return chosen


def build_package(path, baseline):
    doors = open(os.path.join(HERE, "door_objects.zs"), encoding="utf-8").read()
    if baseline:
        doors = doors.replace("DFStartPlace.Place();", "")
    check = open(os.path.join(HERE, "start_check", "zscript.zs"), encoding="utf-8").read().replace('version "4.10"', "")
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("zscript.txt", doors + '\n#include "startcheck.zs"\n')
        z.writestr("startcheck.zs", check)
        z.writestr("mapinfo.txt", 'GameInfo\n{\n\tAddEventHandlers = "DFDoorHandler", "DFStartCheck"\n}\n'
                                  'map MAP01 "Start check"\n{\n\tUsePlayerStartZ\n}\n')


def run_doom(wad, package, folder, timeout, uzdoom):
    log = os.path.join(folder, "log-start.txt")
    if os.path.exists(log):
        os.remove(log)
    command = [sys.executable, QUIET, "--timeout", str(timeout), "--cwd", folder, "--", uzdoom, "-iwad", IWAD, "-stdout",
               "-file", wad, package, "-config", os.path.join(folder, "start.ini"), "-nomonsters", "-skill", "3",
               "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0",
               "+logfile", "start", "+map", "MAP01"]
    with open(os.path.join(folder, "console-start.txt"), "w") as console:
        process = subprocess.Popen(command, stdout=console, stderr=subprocess.STDOUT)
        began, text = time.time(), ""
        while process.poll() is None and time.time() - began < timeout + 5:
            time.sleep(0.5)
            if os.path.exists(log):
                text = open(log, errors="replace").read()
                if "DFSTARTCHECK DONE" in text or "Script error" in text or "Execution could not continue" in text:
                    break
        if process.poll() is None:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True)
            process.wait()
    return open(log, errors="replace").read() if os.path.exists(log) else ""


def check(item, args, package):
    ident, name = item
    slug = "".join(c for c in ident if c.isalnum()).lower()
    folder = os.path.join(args.out, slug)
    wad = os.path.join(folder, slug + ".wad")
    os.makedirs(folder, exist_ok=True)
    if not (args.reuse and os.path.exists(wad)):
        r = converter(ident, "--out", folder, "--runtime-dungeon")
        if r.returncode or not os.path.exists(wad):
            return ident, name, "ERROR", "conversion failed: " + (r.stdout + r.stderr).strip()[-200:]
    log = run_doom(wad, package, folder, args.timeout, args.uzdoom)
    result = re.search(r"DFSTARTCHECK (PASS|FAIL) (.*)", log)
    notes = [m.group(0) for m in re.finditer(r"DFSTART (start floor|safety net).*", log)]
    if not result:
        errors = [l for l in log.splitlines() if "error" in l.lower()][:3]
        return ident, name, "ERROR", "no check result " + " | ".join(errors)
    return ident, name, result.group(1), result.group(2) + ("" if not notes else " || " + " || ".join(notes))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--timeout", type=int, default=40)
    parser.add_argument("--uzdoom", required=True, help="a UZDoom build of this checkout (needs the Doomerfall natives)")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--baseline", action="store_true")
    parser.add_argument("--reuse", action="store_true")
    parser.add_argument("--entrances", action="store_true")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("names", nargs="*")
    args = parser.parse_args()
    os.makedirs(args.out, exist_ok=True)
    items = dungeon_list(args.all) if (args.entrances or args.all) else [(n, n) for n in args.names]
    package = os.path.join(args.out, "start_check.pk3")
    build_package(package, args.baseline)
    began = time.time()
    rows = []
    with concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
        for row in pool.map(lambda item: check(item, args, package), items):
            rows.append(row)
            print(f"{row[2]:5} {row[0]} {row[1]}: {row[3]}", flush=True)
    counts = {k: sum(1 for r in rows if r[2] == k) for k in ("PASS", "FAIL", "ERROR")}
    corrected = sum(1 for r in rows if "DFSTART start floor" in r[3])
    net = sum(1 for r in rows if "DFSTART safety net" in r[3])
    summary = (f"checked {len(rows)}: pass {counts['PASS']}, fail {counts['FAIL']}, error {counts['ERROR']}; "
               f"start height corrected {corrected}, safety net {net}; {'baseline (no DFStartPlace); ' if args.baseline else ''}"
               f"{time.time() - began:.0f} s")
    print(summary)
    with open(os.path.join(args.out, "start_check.txt"), "w") as f:
        f.write("\n".join(f"{r[2]} {r[0]} {r[1]}: {r[3]}" for r in rows) + "\n" + summary + "\n")
    return 0 if counts["PASS"] == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
