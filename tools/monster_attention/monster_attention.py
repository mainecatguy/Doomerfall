"""Monster attention in Privateer's Hold. Both real games, minimized, with DRLA.

usage: monster_attention.py [--stage DIR] [--tag NAME]
Enters Privateer's Hold by its town door, logs every monster's awareness state, then walks up to sleeping monsters
(front: in view; behind: hits them as a punch would) and prints whether each noticed the player (harness.zs).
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
ap.add_argument("--tag", default="run")
ap.add_argument("--extra", action="append", default=[], help="extra UZDoom argument")
ap.add_argument("--stage", default=r"D:\dev\DoomDaggerfall-loop\review\batch30-stage")
ap.add_argument("--control", action="store_true", help="clear every monster's Civil War hate before the noise test")
ap.add_argument("--uzdoom-exe", help="UZDoom build to use instead of the stage's")
ap.add_argument("--pk3", help="doomerfall.pk3 to use instead of the stage's")
args = ap.parse_args()

stage = Path(args.stage)
data, runs = stage / "data", Path(r"D:\dev\DoomDaggerfall-build\monster-attention") / args.tag
shutil.rmtree(runs, ignore_errors=True)
(runs / "saves").mkdir(parents=True)
cache = runs / "cache"
cache.mkdir()
town = cache / f"T{GROUP:05d}.ddt"
shutil.copy(data / "cache" / town.name, town)

door = door_row("dungeon", town, data / "converter")
print("door", " ".join(door[:3]))
harness = runs / "harness.pk3"
with zipfile.ZipFile(harness, "w") as z:
    z.writestr("zscript.txt", (HERE / "harness.zs").read_text().replace("@DOOR@", ", ".join(door[3:8])))
    z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "MAHarness" }\n')
    z.writestr("cvarinfo.txt", "server int ma_control = %d;\n" % int(args.control))

console, uz_log, df_log, launcher = runs / "log-console.txt", runs / "uz.log", runs / "df.log", runs / "launcher.log"
uz = ["-config", str(runs / "uzdoom.ini"), "-savedir", str(runs / "saves"), "-dfbridgelog", str(uz_log), "-noautoload", "-skill", "3",
      "-ddtowncache", str(cache), "-ddconverter", str(data / "converter" / "DungeonConverter.exe"), "-ddarena2", str(ARENA2),
      "+logfile", "console", "+vid_fullscreen", "0", "+wipetype", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
      "+vid_lowerinbackground", "0", "+map", f"DDT{GROUP:05d}"] + args.extra
df = ["-dfbridgelog", str(df_log), "-dfsynctest", str(GAME / "DAGGER"), "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "360"]
timeout = 150
command = [sys.executable, QUIET, "--timeout", str(timeout), "--", str(stage / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
           "--uzdoom", str(args.uzdoom_exe or stage / "uzdoom" / "uzdoom.exe"), "--dfu", str(stage / "dfu" / "DaggerfallUnity.exe"),
           "--iwad", str(GAME / "wads" / "DOOM2.WAD"), "--uzdoom-cwd", str(runs), "--log", str(launcher)]
mods = [MODS / n for n in DRLA] + [data / n for n in DATA] + [stage / "dfitems.pk3", Path(args.pk3) if args.pk3 else stage / "doomerfall.pk3", stage / "doomerfall-drla.pk3", harness]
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
    if "MADONE" in body:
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
for number, line in enumerate(read(console).splitlines(), 1):
    if re.match(r"MA[A-Z]+ |DDWAR|\[bridge\] arrival|DDMON spawn|DDENC", line) or "Script error" in line:
        print(number, line[:400])
