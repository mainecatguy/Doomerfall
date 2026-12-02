"""Quest items at markers: assembles a review folder and runs the paired tests, quietly.

usage: quest_items.py assemble | run NAME --quest QUEST:_place_ [--town] [--marker N] [--turnin] [--load SAVE --id ID] | check
assemble  copies this lane's UZDoom, launcher, bridge and Daggerfall Unity builds, mod and item sprite package
          (tools/item_gallery) over the quest-foes review folder's data.
run       loads the "Bugged" save (inside The Woodwing Residence), or with --town starts in Privateer's Hold's town and
          goes into the dungeon. Daggerfall's -dfquestitemtest starts the shipped quest there with that place's own quest
          item markers; route.zs takes the item with Use and, in a building, leaves and goes back in. --load loads an
          autosave from an earlier run and reports whether the item with --id shows. The route presses Info on the quest
          item before Use; --box grab|steal instead opens the house's furniture container.
check     E1M1 of DOOM.WAD with no bridge, stock and with DRLA.
"""
import argparse
import re
import shutil
import subprocess
import sys
import time
import zipfile
import zlib
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "scripts" / "play"))
argv, sys.argv = sys.argv, sys.argv[:1]
import install  # noqa: E402  (only for its registry isolation)
sys.argv = argv

LOOP = Path(r"D:\dev\DoomDaggerfall-loop\review")
REVIEW = LOOP / "quest-items"
SOURCE = LOOP / "quest-foes"
BUILD = Path(r"D:\dev\DoomDaggerfall-build")
SAVE = LOOP / "findnpc-stage" / "run" / "saves" / "save18.zds"
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
DATA = ("ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3")
SPACE = 9942604  # The Woodwing Residence's interior space, where the "Bugged" save is.
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map", "_harness.pk3:zscript.txt, line")


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def assemble():
    REVIEW.mkdir(parents=True, exist_ok=True)
    for name in ("uzdoom", "data"):
        if not (REVIEW / name).exists():
            shutil.copytree(SOURCE / name, REVIEW / name, ignore=shutil.ignore_patterns("*.ini"))
    shutil.copy2(SOURCE / "doomerfall-drla.pk3", REVIEW / "doomerfall-drla.pk3")
    # This checkout's engine, launcher and bridge, over the sound libraries the quest-foes folder holds.
    shutil.copytree(BUILD / "uzdoom-questsbasic" / "Release", REVIEW / "uzdoom", dirs_exist_ok=True, ignore=shutil.ignore_patterns("*.pdb", "*.ini"))
    shutil.copy2(BUILD / "launcher-questsbasic" / "Release" / "doomerfall-launcher.exe", REVIEW / "doomerfall-launcher.exe")
    if (REVIEW / "dfu").exists():
        shutil.rmtree(REVIEW / "dfu")
    shutil.copytree(REPO / "daggerfall-unity-master" / "Builds" / "Windows64", REVIEW / "dfu",
                    ignore=shutil.ignore_patterns("*.pdb", "*.ini", "*_BackUpThisFolder_ButDontShipItWithYourGame", "stock-harness", "PortableAppdata"))
    plugins = REVIEW / "dfu" / "DaggerfallUnity_Data" / "Plugins" / "x86_64"
    plugins.mkdir(parents=True, exist_ok=True)
    shutil.copy2(BUILD / "bridge-questsbasic" / "Release" / "doomerfall_bridge.dll", plugins / "doomerfall_bridge.dll")
    (REVIEW / "dfu" / "Portable.txt").write_text("")
    install.isolate_registry(REVIEW / "dfu")
    templates = REPO / "daggerfall-unity-master" / "Assets" / "StreamingAssets" / "ItemTemplates.txt"
    if not templates.exists():
        templates = next((REPO / "daggerfall-unity-master" / "Assets").rglob("ItemTemplates.txt"))
    subprocess.check_call(["dotnet", "run", "-c", "Release", "-v", "q", "--project", str(REPO / "tools" / "item_gallery" / "ItemGallery.csproj"),
                           "-p:ItemGalleryBuildRoot=D:\\dev\\DoomDaggerfall-build\\quest-items-gallery\\", "--", str(GAME / "DAGGER" / "ARENA2"), str(templates),
                           str(REPO / "mods" / "daggerfall_items"), str(REVIEW / "dfitems.pk3"), str(REVIEW / "dfitems-manifest.tsv")], stdin=subprocess.DEVNULL)
    subprocess.check_call([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(REVIEW / "doomerfall.pk3")])
    # The one-click demo: the "Bugged" save, with the quest item test in its played (not unattended) form.
    (REVIEW / "play").mkdir(exist_ok=True)
    shutil.copy2(SAVE, REVIEW / "play" / "save18.zds")
    (REVIEW / "play.bat").write_text(read(HERE / "play.bat"), newline="\r\n")
    print("assembled", REVIEW)


def ddt_lumps(path):
    with open(path, "rb") as f:
        f.read(4)
        count = struct.unpack("<i", f.read(4))[0]
        heads = [(f.read(8).rstrip(b"\0").decode(), *struct.unpack("<II", f.read(8))) for _ in range(count)]
        return {name: zlib.decompress(f.read(packed)) if raw else b"" for name, raw, packed in heads}


def harness(path, mode, item_id):
    cache = REVIEW / "data" / "cache"
    exit_row = next(l.split()[1:6] for l in ddt_lumps(cache / f"T{SPACE}.ddt")["DDTOWN"].decode().splitlines() if l.startswith("exit "))
    door = next(l.split() for l in ddt_lumps(cache / "T07154.ddt")["DDDOORS"].decode().splitlines() if l.startswith("1 187853213"))
    text = (HERE / "route.zs").read_text().replace("@EXIT@", ", ".join(exit_row)).replace("@DOOR@", ", ".join(door[3:8]))
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("zscript.txt", text.replace("@MODE@", mode).replace("@ID@", item_id))
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "QIRoute" }\n')


def run(name, quest, town, marker, turnin, load, item_id, box):
    runs = REVIEW / "run"
    saves = runs / "saves"
    saves.mkdir(parents=True, exist_ok=True)
    pk3 = runs / f"{name}_harness.pk3"
    harness(pk3, "box-" + box if box else "load" if load else "dungeon" if town else "building", item_id)
    # A copy, since this run's own autosaves can overwrite the file it loads.
    source = Path(load) if load else SAVE
    shutil.copy2(source, saves / "start.zds")
    uz_log, df_log, console, launcher = runs / f"{name}-uz.log", runs / f"{name}-df.log", runs / f"log-{name}.txt", runs / f"{name}-launcher.log"
    for path in (uz_log, df_log, console, launcher):
        path.unlink(missing_ok=True)
    data = REVIEW / "data"
    uz = ["-noactivate"] + ([] if town else ["-dfflow"]) + ["-config", str(runs / f"{name}.ini"), "-savedir", str(saves), "-dfbridgelog", str(uz_log), "-nosound",
          "-ddtowncache", str(data / "cache"), "-ddconverter", str(data / "converter" / "DungeonConverter.exe"), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"),
          "+logfile", name, "+vid_fullscreen", "0", "+wipetype", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0",
          "+dd_debugmessages", "1", "-file", str(pk3), "-ddmontest"] + (["+map", "DDT07154"] if town else ["-loadgame", "start.zds"])
    df = ["-dfsynctest" if town else "-dfflow", str(GAME / "DAGGER"), "-dfbridgelog", str(df_log), "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "360",
          "-dfquestitemtest", quest, "-dfquestitemmarker", str(marker)] + (["-dfquestitemturnin"] if turnin else [])
    timeout = 90 if load else 200
    command = [sys.executable, QUIET, "--timeout", str(timeout), "--", str(REVIEW / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
               "--uzdoom", str(REVIEW / "uzdoom" / "uzdoom.exe"), "--dfu", str(REVIEW / "dfu" / "DaggerfallUnity.exe"), "--iwad", str(GAME / "wads" / "DOOM2.WAD"),
               "--uzdoom-cwd", str(runs), "--log", str(launcher)]
    for mod in [MODS / n for n in DRLA] + [data / n for n in DATA] + [REVIEW / "dfitems.pk3", REVIEW / "doomerfall.pk3", REVIEW / "doomerfall-drla.pk3"]:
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
        if "QIDONE" in body or box and "menu 5 opened" in read(df_log):  # the window pauses Doom
            reason = "route finished"
            time.sleep(1)
            break
        if any(k in body for k in FATAL):
            reason = "fatal"
            break
    if proc.poll() is None:
        subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc.wait()
    print("stopped:", reason)
    for line in read(console).splitlines():
        if line.startswith("QI") or any(k in line for k in FATAL):
            print(line[:300])
    for line in read(df_log).splitlines():
        if re.search(r"questitemtest|quest item|items: (use|info|opening|activating)|menu 5 opened|ledger restored|error|xception", line):
            print("df", line[:400])
    log = REVIEW / "dfu" / "PortableAppdata" / "Player.log"
    kinds = sorted({l[:150] for l in read(log).splitlines() if "Exception" in l})
    print("Player.log exception kinds:", len(kinds))
    for line in kinds[:4]:
        print("  ", line)
    print("autosaves:", [p.name for p in sorted(saves.glob("*auto*.zds"), key=lambda p: p.stat().st_mtime)[-3:]])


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


ap = argparse.ArgumentParser()
ap.add_argument("command", choices=("assemble", "run", "check"))
ap.add_argument("name", nargs="?", default="t")
ap.add_argument("--quest", default="O0B10Y05:_townhouse_")
ap.add_argument("--town", action="store_true")
ap.add_argument("--marker", type=int, default=0)
ap.add_argument("--turnin", action="store_true")
ap.add_argument("--load")
ap.add_argument("--box", choices=("grab", "steal"), help="building run: Use on the furniture container instead")
ap.add_argument("--id", default="")
args = ap.parse_args()
if args.command == "assemble":
    assemble()
elif args.command == "run":
    run(args.name, args.quest, args.town, args.marker, args.turnin, args.load, args.id, args.box)
else:
    check()
