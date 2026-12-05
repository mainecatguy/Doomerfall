"""A quest with a far target, played with real fast travel to the reward (questsfull 02).

usage: quest_travel.py assemble | go NAME | enter NAME --load SAVE | back NAME --load SAVE | check
assemble  REVIEW gets this checkout's UZDoom, bridge, launcher, Daggerfall Unity, converter and runtime package, laid
          out by quest_foes.py's own assemble (its data and the "Bugged" save). QT_BUILD names the build folder suffix
          (default quiet: uzdoom-quiet, bridge-quiet, launcher-quiet under DoomDaggerfall-build).
go        the Bugged save (in The Woodwing Residence, town map DDT08733). Daggerfall's -dfquestfoetest QUEST:remote starts
          the shipped quest unchanged with an NPC of the house as its giver. The route walks out of the house, opens
          Daggerfall's travel map through Doom's real command (-dfuitest), and Daggerfall's -dftraveltest presses Begin
          for the quest's own place (quest:QUEST:_place_). It stops on the far location's town map (the map change
          autosaves there).
enter     loads that autosave and goes in through the location's dungeon door, read from Doom's town cache (the
          dungeon autosaves on entry).
back      loads the dungeon autosave: the quest leader is killed (-ddmontest), out through the dungeon's exit (read from
          the dungeon cache), real fast travel home (-dftraveltest X,Y), into The Woodwing Residence through its door,
          where -dfquestturnin uses the giver as Doom's Use does.
The stages are separate launches because the far town and dungeon are converted at run time, so their doors are only
known (to this script, from Doom's cache) after the stage that first visits them.
teleport  A0C00Y06 (An Unexpected Journey) from the Bugged save: questsbasic's teleport.zs watches Doom follow the
          quest's 'teleport pc' into the hiding place dungeon (a regression check of dd_questmove.cpp).
building  the Bugged save: out of the house, then Daggerfall's -dfbuildingmovetest sends a quest move into the house
          with no start point; Doom should go in to the door's landing and Daggerfall release its hold.
check     E1M1 of DOOM.WAD with no bridge, stock and with DRLA.
"""
import argparse
import os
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
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "scripts" / "play"))
argv, sys.argv = sys.argv, sys.argv[:1]
import install  # noqa: E402  (only for its registry isolation)
sys.argv = argv

REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\quests-travel2")
STAGE = Path(r"D:\dev\DoomDaggerfall-loop\review\findnpc-stage")
SAVE = STAGE / "run" / "saves" / "save18.zds"
BUILD = Path(r"D:\dev\DoomDaggerfall-build")
SUFFIX = os.environ.get("QT_BUILD", "quiet")
TOOLS = BUILD / f"questtravel-{SUFFIX}"  # this checkout's converter and runtime package
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
DATA = ("ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3")
HOME_SPACE = 9942604  # The Woodwing Residence
HOME_TOWN = "T08733W.ddt"  # its town map DDT08733 (the go stage logs its map pixel as trip 1's start)
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map", "_harness.pk3:zscript.txt, line")


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def ddt_lumps(path):
    with open(path, "rb") as f:
        f.read(4)
        count = struct.unpack("<i", f.read(4))[0]
        heads = [(f.read(8).rstrip(b"\0").decode(), *struct.unpack("<II", f.read(8))) for _ in range(count)]
        return {name: zlib.decompress(f.read(packed)) if raw else b"" for name, raw, packed in heads}


def cache_files():
    for path in sorted((REVIEW / "data" / "cache").glob("T*.ddt")):
        try:
            yield path, ddt_lumps(path)
        except Exception:  # a file still being written
            continue


def town_door(town_map):
    """The dungeon door (DDDOORS kind 1) on this town map, and the dungeon's map id."""
    for path, lumps in cache_files():
        if f"map {town_map}" in lumps.get("DDTOWN", b"").decode():
            for line in lumps.get("DDDOORS", b"").decode().splitlines():
                f = line.split()
                if len(f) == 8 and f[0] == "1":
                    return f[3:8], int(f[1])
    raise SystemExit(f"no dungeon door on {town_map} in the cache")


def dungeon_exit(map_id):
    for path, lumps in cache_files():
        text = lumps.get("DDDUNGN", b"").decode()
        if f"mapid {map_id}" in text:
            return re.search(r"^map (\S+)", text, re.M).group(1), next(l.split()[1:6] for l in text.splitlines() if l.startswith("exit "))
    raise SystemExit(f"dungeon {map_id} is not in the cache")


def home_door_and_exit():
    door = next(l.split() for l in ddt_lumps(REVIEW / "data" / "cache" / HOME_TOWN)["DDDOORS"].decode().splitlines() if l.startswith(f"0 {HOME_SPACE} "))
    town = ddt_lumps(REVIEW / "data" / "cache" / f"T{HOME_SPACE}.ddt")["DDTOWN"].decode()
    return door[3:8], next(l.split()[1:6] for l in town.splitlines() if l.startswith("exit "))


def assemble():
    os.environ.update(QF_REVIEW=str(REVIEW), QF_UZ=f"uzdoom-{SUFFIX}", QF_BRIDGE=f"bridge-{SUFFIX}", QF_LAUNCHER=f"launcher-{SUFFIX}")
    sys.path.insert(0, str(REPO / "tools" / "quest_foes"))
    import quest_foes
    converter = TOOLS / "converter"
    subprocess.check_call(["dotnet", "build", str(REPO / "tools" / "dungeon_converter" / "DungeonConverter.csproj"), "-c", "Release", "-v", "q", "-o", str(converter),
                           f"-p:DungeonConverterBuildRoot={TOOLS / 'obj'}\\"], stdin=subprocess.DEVNULL)
    runtime = TOOLS / "ddruntime.pk3"
    subprocess.check_call([str(converter / "DungeonConverter.exe"), "--runtime-assets", "--out", str(runtime), "--arena2", str(GAME / "DAGGER" / "ARENA2"),
                           "--dfu-fonts", str(REPO / "daggerfall-unity-master" / "Assets" / "Resources" / "Fonts")], stdin=subprocess.DEVNULL)
    quest_foes.assemble(runtime)
    shutil.copytree(converter, REVIEW / "data" / "converter", dirs_exist_ok=True)


def launch(name, extra_uz, extra_df, timeout, save, runs=None, harness=True):
    runs = runs or REVIEW / "run"
    saves = runs / "saves"
    saves.mkdir(parents=True, exist_ok=True)
    shutil.copy2(save, saves / "start.zds")  # a fresh copy each run: the run's own autosaves can overwrite the file it loads
    uz_log, df_log, console, launcher = runs / f"{name}-uz.log", runs / f"{name}-df.log", runs / f"log-{name}.txt", runs / f"{name}-launcher.log"
    for path in (uz_log, df_log, console, launcher):
        path.unlink(missing_ok=True)
    data = REVIEW / "data"
    uz = ["-noactivate", "-dfflow", "-config", str(runs / f"{name}.ini"), "-savedir", str(saves), "-dfbridgelog", str(uz_log), "-nosound",
          "-ddtowncache", str(data / "cache"), "-ddconverter", str(data / "converter" / "DungeonConverter.exe"), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"),
          "+logfile", name, "+vid_fullscreen", "0", "+wipetype", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0",
          "+dd_debugmessages", "1" if harness else "0", "-loadgame", "start.zds"] + extra_uz
    df = ["-dfflow", str(GAME / "DAGGER"), "-dfbridgelog", str(df_log), "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "360"] + extra_df
    command = [sys.executable, QUIET, "--timeout", str(timeout), "--", str(REVIEW / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
               "--uzdoom", str(REVIEW / "uzdoom" / "uzdoom.exe"), "--dfu", str(REVIEW / "dfu" / "DaggerfallUnity.exe"), "--iwad", str(GAME / "wads" / "DOOM2.WAD"),
               "--uzdoom-cwd", str(runs), "--log", str(launcher)]
    for mod in [MODS / n for n in DRLA] + [data / n for n in DATA] + [REVIEW / "dfitems.pk3", REVIEW / "doomerfall.pk3", REVIEW / "doomerfall-drla.pk3"]:
        command += ["--mod", str(mod)]
    for arg in uz:
        command += ["--uzdoom-arg", arg]
    for arg in df:
        command += ["--dfu-arg", arg]
    started = time.time()
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    reason, end = "timeout", time.time() + timeout + 3
    while time.time() < end and proc.poll() is None:
        time.sleep(0.5)
        body = read(console)
        if "QTDONE" in body or "QFDONE" in body:
            reason = "route finished"
            time.sleep(2)
            break
        if any(k in body for k in FATAL):
            reason = "fatal"
            break
    if proc.poll() is None:
        subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc.wait()
    print(f"stopped: {reason} after {time.time() - started:.0f} s")
    newest = max((p for p in saves.glob("*-auto*.zds") if p.stat().st_mtime > started), key=lambda p: p.stat().st_mtime, default=None)
    print("newest autosave:", newest)
    return console, df_log


def stage(name, mode, quest, place, turnin, load):
    runs = REVIEW / "run"
    runs.mkdir(parents=True, exist_ok=True)
    hdoor, hexit = home_door_and_exit()
    values = {"@MODE@": mode, "@HOMEDOOR@": hdoor, "@HOMEEXIT@": hexit, "@DOOR@": ["0"] * 5, "@DEXIT@": ["0"] * 5, "@DMAP@": "-"}
    uz, df = ["-ddmontest", "+dd_ui_test_hold", "1"], ["-dfbuildingmovetest"] if mode == "building" else ["-dfquestfoetest", f"{quest}:remote"]
    if mode == "go":
        uz += ["-dfuitest", "1"]
        df += ["-dftraveltest", f"quest:{quest}:{place}"]
    if mode == "enter":
        door, map_id = town_door(args.town)
        values["@DOOR@"] = door
        print("dungeon door", door, "dungeon", map_id)
    if mode == "back":
        dmap, dexit = dungeon_exit(args.dungeon)
        values["@DEXIT@"], values["@DMAP@"] = dexit, dmap
        uz += ["-dfuitest", "1"]
        df += ["-dftraveltest", args.home + "/day", "-dfquestturnin", turnin]
        print("dungeon", dmap, "exit", dexit)
    text = (HERE / "travel.zs").read_text()
    for key, value in values.items():
        text = text.replace(key, ", ".join(value) if isinstance(value, list) else value)
    harness = runs / f"{name}_harness.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", text)
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "QTRoute" }\n')
    console, df_log = launch(name, ["-file", str(harness)] + uz, df, {"go": 300, "enter": 240, "back": 480, "building": 200}[mode], load or SAVE)
    for line in read(console).splitlines():
        if line.startswith(("QT", "DDTRAVEL", "DDTRANSITION")) or "quest move" in line or any(k in line for k in FATAL):
            print(line[:300])
    for line in read(df_log).splitlines():
        if re.search(r"buildingmovetest:|questfoetest: (started|turn|quest giver|could|[A-Z0-9]{8} )|traveltest:|quest move|transition \d|save: |error|xception", line):
            print("df", line[:260])


def teleport(name):
    runs = REVIEW / "run"
    runs.mkdir(parents=True, exist_ok=True)
    harness = runs / f"{name}_harness.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", (REPO / "tools" / "quest_foes" / "teleport.zs").read_text().replace("@LOAD@", "false").replace("@FAIL@", "false").replace("@FINISH@", "0").replace("@FAILSECONDS@", "60"))
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "QFTeleport" }\n')
    console, df_log = launch(name, ["-file", str(harness), "-ddmontest"], ["-dfquestfoetest", "A0C00Y06:_hidingplace_", "-dfquestset", "_shortdelay_"], 260, SAVE)
    for line in read(console).splitlines():
        if line.startswith(("QF", "DDTRAVEL", "DDTRANSITION")) or "quest move" in line or any(k in line for k in FATAL):
            print(line[:300])
    for line in read(df_log).splitlines():
        if re.search(r"questfoetest: (started|could)|quest move|transition \d|save: |error|xception", line):
            print("df", line[:260])


def check():
    runs = REVIEW / "run"
    runs.mkdir(parents=True, exist_ok=True)
    for label, mods in (("stock", []), ("drla", [str(MODS / n) for n in DRLA])):
        log = runs / f"log-check-{label}.txt"
        log.unlink(missing_ok=True)
        command = [sys.executable, QUIET, "--timeout", "30", "--cwd", str(runs), "--", str(REVIEW / "uzdoom" / "uzdoom.exe"), "-noactivate", "-iwad", str(GAME / "wads" / "DOOM.WAD"),
                   "-config", str(runs / f"check-{label}.ini"), "-nosound", "-noautoload", "-skill", "3", "-file", *mods, str(REVIEW / "doomerfall.pk3"), "+logfile", f"check-{label}",
                   "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+vid_fullscreen", "0", "+map", "E1M1", "+wait 140;quit"]
        code = subprocess.call(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        body = read(log)
        print(label, "exit", code, "| script errors", sum("Script error" in l for l in body.splitlines()),
              "| fatal", any(k in body for k in FATAL), "| E1M1 reached", "E1M1" in body)


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("command", choices=("assemble", "go", "enter", "back", "building", "teleport", "check"))
ap.add_argument("name", nargs="?", default="t")
ap.add_argument("--quest", default="L0B10Y01", help="a shipped quest whose place is a remote dungeon")
ap.add_argument("--place", default="_mondung_", help="the quest's Place symbol to travel to")
ap.add_argument("--turnin", default="_S.02_", help="with back: the task after which the giver is used")
ap.add_argument("--home", default="259,198", help="with back: the home map pixel (the go stage's 'trip 1 from pixel')")
ap.add_argument("--load", help="with enter and back: the autosave the previous stage made")
ap.add_argument("--town", help="with enter: the far town's Doom map (the go stage's QTARRIVED line)")
ap.add_argument("--dungeon", type=int, help="with back: the dungeon's map id (the enter stage's door line)")
args = ap.parse_args()
if args.command == "assemble":
    assemble()
elif args.command == "check":
    check()
elif args.command == "teleport":
    teleport(args.name)
else:
    stage(args.name, args.command, args.quest, args.place, args.turnin, Path(args.load) if args.load else None)
