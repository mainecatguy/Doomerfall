"""Does a new map roll ammo tiers with the previous area's level? Both real games, minimized, with DRLA.

usage: ammo_level_change.py house|dungeon [--stage DIR]
Starts outdoors in the test town, makes Doom's last received area level 30, enters a house or Privateer's Hold (real
level 1) by its town door, and prints the ammo handler's state per tic, Doom's area level reports, and every ammo roll.
STAGE is a built staging folder (uzdoom, dfu, data, launcher, mods).
"""
import argparse
import re
import shutil
import struct
import subprocess
import sys
import time
import zipfile
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
ARENA2 = GAME / "DAGGER" / "ARENA2"
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
DATA = ["ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3"]
GROUP = 7154
DUNGEON_DOOR = "1 187853213"
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map")


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def lumps(path):
    with open(path, "rb") as f:
        f.read(4)
        count = struct.unpack("<i", f.read(4))[0]
        heads = [(f.read(8).rstrip(b"\0").decode(), *struct.unpack("<II", f.read(8))) for _ in range(count)]
        return {name: zlib.decompress(f.read(packed)) if raw else b"" for name, raw, packed in heads}


def door_row(mode, town, converter):
    rows = [l.split() for l in lumps(town)["DDDOORS"].decode().splitlines()]
    if mode == "dungeon":
        return next(r for r in rows if " ".join(r[:2]) == DUNGEON_DOOR)
    text = subprocess.run(["dotnet", str(converter / "DungeonConverter.dll"), "--group", str(GROUP), "--list-buildings", "--arena2", str(ARENA2)],
                          stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace").stdout
    types = {int(n): k for n, k in re.findall(r"BUILDING (\d+) (\S+)", text)}
    return next(r for r in rows if r[0] == "0" and types.get(int(r[1]), "").startswith("House") and types[int(r[1])] != "HouseForSale")


ap = argparse.ArgumentParser()
ap.add_argument("mode", choices=("house", "dungeon"))
ap.add_argument("--stage", default=r"D:\dev\DoomDaggerfall-loop\review\batch29-stage")
args = ap.parse_args()

stage = Path(args.stage)
data, runs = stage / "data", Path(r"D:\dev\DoomDaggerfall-build\ammo-level-change") / args.mode
shutil.rmtree(runs, ignore_errors=True)
(runs / "saves").mkdir(parents=True)
cache = runs / "cache"
cache.mkdir()
town = cache / f"T{GROUP:05d}.ddt"
shutil.copy(data / "cache" / town.name, town)

door = door_row(args.mode, town, data / "converter")
print("door", " ".join(door[:3]))
harness = runs / "harness.pk3"
with zipfile.ZipFile(harness, "w") as z:
    z.writestr("zscript.txt", (HERE / "harness.zs").read_text().replace("@DOOR@", ", ".join(door[3:8])))
    z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "ALHarness" }\n')

console, uz_log, df_log, launcher = runs / "log-console.txt", runs / "uz.log", runs / "df.log", runs / "launcher.log"
uz = ["-config", str(runs / "uzdoom.ini"), "-savedir", str(runs / "saves"), "-dfbridgelog", str(uz_log), "-noautoload", "-skill", "3",
      "-ddtowncache", str(cache), "-ddconverter", str(data / "converter" / "DungeonConverter.exe"), "-ddarena2", str(ARENA2),
      "+logfile", "console", "+vid_fullscreen", "0", "+wipetype", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
      "+vid_lowerinbackground", "0", "+map", f"DDT{GROUP:05d}"]
df = ["-dfbridgelog", str(df_log), "-dfsynctest", str(GAME / "DAGGER"), "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "360"]
timeout = 110
command = [sys.executable, QUIET, "--timeout", str(timeout), "--", str(stage / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
           "--uzdoom", str(stage / "uzdoom" / "uzdoom.exe"), "--dfu", str(stage / "dfu" / "DaggerfallUnity.exe"),
           "--iwad", str(GAME / "wads" / "DOOM2.WAD"), "--uzdoom-cwd", str(runs), "--log", str(launcher)]
mods = [MODS / n for n in DRLA] + [data / n for n in DATA] + [stage / "dfitems.pk3", stage / "doomerfall.pk3", stage / "doomerfall-drla.pk3", harness]
for mod in mods:
    command += ["--mod", str(mod)]
for arg in uz:
    command += ["--uzdoom-arg", arg]
for arg in df:
    command += ["--dfu-arg", arg]
proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
reason, end = "timeout", time.time() + timeout + 3
while time.time() < end and proc.poll() is None:
    time.sleep(0.25)
    body = read(console)
    if "ALDONE" in body:
        reason = "harness finished"
        time.sleep(1)
        break
    if any(k in body for k in FATAL):
        reason = "fatal"
        break
if proc.poll() is None:
    subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    proc.wait()
print("stopped:", reason, "| logs in", runs)
rolls = 0
for number, line in enumerate(read(console).splitlines(), 1):
    if line.startswith("DFAMMO drop") or line.startswith("DFAMMO jackpot"):
        rolls += 1
        if rolls > 6 and "level 30" not in line:
            continue
    if re.match(r"AL[A-Z]+ |DFAMMO (drop|jackpot)|doomitems: area level|DDTRANSITION|DDSTITCH|\[bridge\] arrival", line) or "Script error" in line:
        print(number, line[:220])
levels = {}
for found in re.findall(r"DFAMMO (?:drop|jackpot) .* level (-?\d+)", read(console)):
    levels[found] = levels.get(found, 0) + 1
print("rolls by level:", levels)
