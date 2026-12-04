"""Windows Daggerfall opens by itself (DFB_KIND_UI_ASK): does Doom show each one? Both real games, minimized, with DRLA.

usage: own_window.py [normal|noshared] [--stage DIR] [--label NAME]
  normal    Doom starts in the test town as other paired tests do (+map). Daggerfall (-dfownwindowtest) opens a quest
            message, a yes/no prompt, the guild window, a quest offer, the level-up sheet, two chained windows, then
            one the moment it follows Doom through a house door. Each must be shown in Doom.
  noshared  As quest_foes.py town runs did: Doom also gets -dfflow, so it has no game both halves agree on and can
            never show a Daggerfall window. Each must be closed unseen and logged, never ignored.
STAGE is a staging folder (uzdoom, dfu, data, launcher, mods). Prints the ownwin and ui lines of both logs.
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
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map")


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def lumps(path):
    with open(path, "rb") as f:
        f.read(4)
        count = struct.unpack("<i", f.read(4))[0]
        heads = [(f.read(8).rstrip(b"\0").decode(), *struct.unpack("<II", f.read(8))) for _ in range(count)]
        return {name: zlib.decompress(f.read(packed)) if raw else b"" for name, raw, packed in heads}


def house_door(town, converter):
    rows = [l.split() for l in lumps(town)["DDDOORS"].decode().splitlines()]
    text = subprocess.run(["dotnet", str(converter / "DungeonConverter.dll"), "--group", str(GROUP), "--list-buildings", "--arena2", str(ARENA2)],
                          stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace").stdout
    types = {int(n): k for n, k in re.findall(r"BUILDING (\d+) (\S+)", text)}
    return next(r for r in rows if r[0] == "0" and types.get(int(r[1]), "").startswith("House") and types[int(r[1])] != "HouseForSale")


def check(stage):
    """DOOM.WAD E1M1 without a bridge, stock and with DRLA: the engine change must stay inactive there."""
    runs = Path(r"D:\dev\DoomDaggerfall-build\own-window") / "check"
    runs.mkdir(parents=True, exist_ok=True)
    for label, mods in (("stock", []), ("drla", [str(MODS / n) for n in DRLA])):
        log = runs / f"log-check-{label}.txt"
        log.unlink(missing_ok=True)
        command = [sys.executable, QUIET, "--timeout", "30", "--cwd", str(runs), "--", str(stage / "uzdoom" / "uzdoom.exe"), "-noactivate", "-iwad", str(GAME / "wads" / "DOOM.WAD"),
                   "-config", str(runs / f"check-{label}.ini"), "-nosound", "-noautoload", "-skill", "3", "-file", *mods, str(stage / "doomerfall.pk3"), "+logfile", f"check-{label}",
                   "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+vid_fullscreen", "0", "+map", "E1M1", "+wait 140;quit"]
        code = subprocess.call(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        body = read(log)
        print(label, "exit", code, "| script errors", sum("Script error" in l for l in body.splitlines()),
              "| fatal", any(k in body for k in FATAL), "| E1M1 reached", "E1M1" in body)


ap = argparse.ArgumentParser()
ap.add_argument("mode", nargs="?", default="normal", choices=("normal", "noshared", "check"))
ap.add_argument("--stage", default=r"D:\dev\DoomDaggerfall-build\own-window-stage")
ap.add_argument("--label", default="")
ap.add_argument("--visible", action="store_true", help="the owner's demo: both games on screen, not minimized")
args = ap.parse_args()

stage = Path(args.stage)
if args.mode == "check":
    check(stage)
    sys.exit(0)
data, runs = stage / "data", Path(r"D:\dev\DoomDaggerfall-build\own-window") / (args.label or args.mode)
shutil.rmtree(runs, ignore_errors=True)
(runs / "saves").mkdir(parents=True)
cache = runs / "cache"
cache.mkdir()
town = cache / f"T{GROUP:05d}.ddt"
shutil.copy(data / "cache" / town.name, town)

door = house_door(town, data / "converter")
print("door", " ".join(door[:3]))
harness = runs / "harness.pk3"
with zipfile.ZipFile(harness, "w") as z:
    z.writestr("zscript.txt", (HERE / "harness.zs").read_text().replace("@DOOR@", ", ".join(door[3:8])))
    z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "OWHarness" }\n')

console, uz_log, df_log, launcher = runs / "console.log", runs / "uz.log", runs / "df.log", runs / "launcher.log"
uz = (["-dfflow"] if args.mode == "noshared" else []) + [
      "-config", str(runs / "uzdoom.ini"), "-savedir", str(runs / "saves"), "-dfbridgelog", str(uz_log), "-noautoload", "-skill", "3",
      "-ddtowncache", str(cache), "-ddconverter", str(data / "converter" / "DungeonConverter.exe"), "-ddarena2", str(ARENA2),
      "+logfile", "console", "+vid_fullscreen", "0", "+wipetype", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
      "+vid_lowerinbackground", "0", "+map", f"DDT{GROUP:05d}"]
df = ["-dfbridgelog", str(df_log), "-dfsynctest", str(GAME / "DAGGER"), "-dfownwindowtest",
      "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "360"]
timeout = 120
command = ([] if args.visible else [sys.executable, QUIET, "--timeout", str(timeout), "--"]) + [str(stage / "doomerfall-launcher.exe")] + ([] if args.visible else ["--minimized"]) + ["--nodraw",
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
    if "ownwin: done" in read(df_log):
        reason = "test finished"
        time.sleep(1)
        break
    if any(k in read(console) for k in FATAL):
        reason = "fatal"
        break
if proc.poll() is None:
    subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    proc.wait()
print("stopped:", reason, "| logs in", runs)
print("--- Daggerfall")
for line in read(df_log).splitlines():
    if "ownwin:" in line or "by itself" in line or "closed it unseen" in line or "kept it" in line or "has not shown" in line or re.search(r"ui: menu \d+ (opened|closed)", line):
        print(line[:200])
print("--- Doom")
for line in read(uz_log).splitlines():
    if re.search(r"ui: (cannot show|showing the window|Daggerfall asked|Daggerfall opened menu|closed \()", line) or "transition" in line:
        print(line[:200])
for line in read(console).splitlines():
    if line.startswith("OWDOOR") or "Script error" in line or any(k in line for k in FATAL):
        print(line[:200])
done = re.search(r"ownwin: done shown (\d+) unseen (\d+) kept (\d+) failed (\d+)", read(df_log))
if not done:
    print("RESULT: FAIL, the test did not finish")
    sys.exit(1)
shown, unseen, kept, failed = map(int, done.groups())
# normal: all 8 shown. noshared: the level-up sheet kept open with its points, the other 7 closed unseen and logged.
ok = failed == 0 and ((shown, unseen, kept) == (8, 0, 0) if args.mode == "normal" else (shown, unseen, kept) == (0, 7, 1))
print("RESULT:", "PASS" if ok else "FAIL", f"shown {shown} unseen {unseen} kept {kept} failed {failed}")
sys.exit(0 if ok else 1)
