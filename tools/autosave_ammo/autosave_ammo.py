"""Does the map-change autosave keep a dungeon's map ammo untiered? Both real games, minimized, with DRLA.

usage: autosave_ammo.py save|load|inspect|compare [--stage DIR] [--pk3 FILE] [--root DIR] [--name RUN]
save:    starts outdoors in the test town and enters Privateer's Hold by its town door, so the arrival autosave is made;
         logs the ammo handler's state on each tic, and the bridge's save lines.
inspect: counts the loose ammo classes stored in that autosave's map (plain Doom/DRLA ammo against DFAmmo_ tiers).
load:    loads that autosave in fresh copies of both games, logs plain and tiered pickups for ten seconds, then puts the
         player on one plain pickup and logs what it gave.
compare: the tier rolls of the save run's fresh arrival against a load run's (--name, default "load"); SAME means
         the loaded dungeon got the tiers it would have had without loading.
STAGE is a built staging folder (uzdoom, dfu, data, launcher, mods). Logs: D:\\dev\\DoomDaggerfall-build\\autosave-ammo.
"""
import argparse
import json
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
ROOT = Path(r"D:\dev\DoomDaggerfall-build\autosave-ammo")
PLAIN = re.compile(r"^(RL)?(Clip|ClipBox|Shell|ShellBox|RocketAmmo|RocketBox|Cell|CellPack)$")


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def lumps(path):
    with open(path, "rb") as f:
        f.read(4)
        count = struct.unpack("<i", f.read(4))[0]
        heads = [(f.read(8).rstrip(b"\0").decode(), *struct.unpack("<II", f.read(8))) for _ in range(count)]
        return {name: zlib.decompress(f.read(packed)) if raw else b"" for name, raw, packed in heads}


def autosaves():
    return sorted((ROOT / "saves").glob("auto*.zds"), key=lambda p: p.stat().st_mtime)


def inspect():
    saves = autosaves()
    if not saves:
        sys.exit("no autosave from the save run")
    save = saves[-1]
    print("autosave", save.name)
    with zipfile.ZipFile(save) as z:
        print("entries:", ", ".join(z.namelist()))
        for name in z.namelist():
            if not name.endswith(".json") or name in ("info.json", "globals.json"):
                continue
            text = z.read(name).decode(errors="replace")
            classes = re.findall(r'"classtype"\s*:\s*"([^"]+)"', text)
            if not classes:
                continue
            plain, tiered = {}, {}
            for c in classes:
                if PLAIN.match(c):
                    plain[c] = plain.get(c, 0) + 1
                elif c.startswith("DFAmmo_"):
                    tiered[c] = tiered.get(c, 0) + 1
            print(f"{name}: {len(classes)} objects; plain ammo {sum(plain.values())} {plain}; tiered {sum(tiered.values())} {tiered}")
            print("  (plain counts include any carried by the player: Doom reserve ammo is the same class)")


def compare(name):
    """The tier rolls the save run made on its fresh arrival, against those a load run made: the same rolls (type, tier,
    spot, level, size) mean the load gave each pickup the tier it would have had without loading."""
    def rolls(folder):
        lines = read(ROOT / folder / "log-console.txt").splitlines()
        return sorted(l.strip() for l in lines if re.match(r"DFAMMO (drop|jackpot|size) ", l))
    fresh, loaded = rolls("save"), rolls(name)
    print(f"fresh arrival: {len(fresh)} roll lines; after load ({name}): {len(loaded)}")
    only_fresh = [l for l in fresh if l not in loaded]
    only_loaded = [l for l in loaded if l not in fresh]
    for l in only_fresh:
        print("  only fresh: ", l)
    for l in only_loaded:
        print("  only loaded:", l)
    print("SAME" if fresh == loaded and fresh else "DIFFERENT")


def run(mode, stage):
    data = stage / "data"
    runs = ROOT / (args.name or mode)
    shutil.rmtree(runs, ignore_errors=True)
    runs.mkdir(parents=True)
    saves = ROOT / "saves"
    if mode == "save":
        shutil.rmtree(saves, ignore_errors=True)
    saves.mkdir(parents=True, exist_ok=True)
    found = autosaves()
    if mode == "load" and not found:
        sys.exit("no autosave from the save run")
    cache = runs / "cache"
    cache.mkdir()
    town = cache / f"T{GROUP:05d}.ddt"
    shutil.copy(data / "cache" / town.name, town)
    rows = [l.split() for l in lumps(town)["DDDOORS"].decode().splitlines()]
    door = next(r for r in rows if " ".join(r[:2]) == DUNGEON_DOOR)
    harness = runs / "harness.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", (HERE / "harness.zs").read_text().replace("@DOOR@", ", ".join(door[3:8])).replace("@MODE@", mode))
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "AAHarness" }\n')

    console, uz_log, df_log, launcher = runs / "log-console.txt", runs / "uz.log", runs / "df.log", runs / "launcher.log"
    uz = ["-config", str(runs / "uzdoom.ini"), "-savedir", str(saves), "-dfbridgelog", str(uz_log), "-noautoload", "-skill", "3",
          "-ddtowncache", str(cache), "-ddconverter", str(data / "converter" / "DungeonConverter.exe"), "-ddarena2", str(ARENA2),
          "+logfile", "console", "+vid_fullscreen", "0", "+wipetype", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
          "+vid_lowerinbackground", "0", "+map", f"DDT{GROUP:05d}"]
    if mode == "load":
        uz += ["-dfloadtest", f"resume:{found[-1]}"]
    df = ["-dfbridgelog", str(df_log), "-dfsynctest", str(GAME / "DAGGER"), "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "360"]
    timeout = 120
    command = [sys.executable, QUIET, "--timeout", str(timeout), "--", str(stage / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
               "--uzdoom", str(stage / "uzdoom" / "uzdoom.exe"), "--dfu", str(stage / "dfu" / "DaggerfallUnity.exe"),
               "--iwad", str(GAME / "wads" / "DOOM2.WAD"), "--uzdoom-cwd", str(runs), "--log", str(launcher)]
    main = Path(args.pk3) if args.pk3 else stage / "doomerfall.pk3"
    mods = [MODS / n for n in DRLA] + [data / n for n in DATA] + [stage / "dfitems.pk3", main, stage / "doomerfall-drla.pk3", harness]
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
        if "AADONE" in body:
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
            if rolls > 3:
                continue
        if re.match(r"AA[A-Z]+ |DFAMMO (drop|jackpot)|doomitems: area level|\[bridge\] (arrival|save)", line) or "Script error" in line \
                or "Autosave" in line or "dfa_take" in line:
            print(number, line[:220])
    print("rolls:", rolls)
    for line in read(uz_log).splitlines():
        if re.search(r"save|arrival|load", line):
            print("uz.log", line[:220])
    for line in read(df_log).splitlines():
        if "dfa_take" in line or "ammo" in line.lower():
            print("df.log", line[:220])


ap = argparse.ArgumentParser()
ap.add_argument("mode", choices=("save", "load", "inspect", "compare"))
ap.add_argument("--stage", default=r"D:\dev\DoomDaggerfall-loop\review\batch41-stage")
ap.add_argument("--pk3", help="a doomerfall.pk3 to use instead of the stage's (a build of the current mods/doomerfall/src)")
ap.add_argument("--name", help="the run's log folder under the root (default: the mode)")
ap.add_argument("--root",help="log and save folder (default D:\\dev\\DoomDaggerfall-build\\autosave-ammo)")
args = ap.parse_args()
if args.root:
    ROOT = Path(args.root)
if args.mode == "inspect":
    inspect()
elif args.mode == "compare":
    compare(args.name or "load")
else:
    run(args.mode, Path(args.stage))
