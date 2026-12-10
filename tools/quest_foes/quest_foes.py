"""Quest foes as mook packs: assembles a review folder and runs the paired "Bugged" save test, minimized.

usage: quest_foes.py runtime | assemble [--runtime PK3] | run NAME [--quest QUEST [--kills N] [--load SAVE]] | check
runtime   builds the converter and a runtime package that holds every faction billboard (FACTION.TXT "flat:").
assemble  copies this lane's UZDoom, Daggerfall Unity and bridge builds into REVIEW, with the find-NPC stage's data
          (or DATA_OVERRIDE's runtime package when given with --runtime), and copies the "Bugged" save (never run in
          the owner's folder).
run       loads that save (inside The Woodwing Residence). Daggerfall's -dfquestfoetest starts a test quest with a
          giant scorpion at a marker in this building and a 'create foe' giant rat ambush; Doom should spawn each as a
          mook pack, the harness kills their leaders (-ddmontest), and the quest's 'killed' tasks should trigger.
          With --quest (a shipped quest such as M0C00Y11 or B0C00Y13) Daggerfall starts that quest with its first Place
          moved to this building, and route.zs kills one follower and then quest leaders (N kills in all), leaves
          through the exit door (the map change autosaves), and goes back in. --load SAVE loads that autosave instead
          of the "Bugged" save, where the quest is already running, and makes the same trip without killing.
          --stay with --load of a save in a dungeon starts the quest there (its Place moved to that dungeon) and only
          kills and counts (the route does not know a dungeon's exit).
check     E1M1 of DOOM.WAD with no bridge, stock and with DRLA.
"""
import argparse
import re
import shutil
import struct
import subprocess
import sys
import time
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "scripts" / "play"))
argv, sys.argv = sys.argv, sys.argv[:1]
import install  # noqa: E402  (only for its registry isolation)
sys.argv = argv

REVIEW = Path(__import__("os").environ.get("QF_REVIEW", r"D:\dev\DoomDaggerfall-loop\review\quest-foes"))  # QF_REVIEW: another lane's folder
STAGE = Path(r"D:\dev\DoomDaggerfall-loop\review\findnpc-stage")
SAVE = STAGE / "run" / "saves" / "save18.zds"
BUILD = Path(r"D:\dev\DoomDaggerfall-build")
# Build folders (relative to BUILD); QF_UZ, QF_BRIDGE and QF_LAUNCHER name another lane's.
import os  # noqa: E402
UZ_BUILD, BRIDGE_BUILD, LAUNCHER_BUILD = (os.environ.get(k, d) for k, d in (("QF_UZ", "uzdoom-questsbasic"), ("QF_BRIDGE", "bridge-questsbasic"), ("QF_LAUNCHER", "launcher-questsbasic")))
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
DATA = ("ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3")
SPACE = 9942604  # The Woodwing Residence's interior space, where the "Bugged" save is.
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map", "_harness.pk3:zscript.txt, line")


def runtime_package():
    """Builds this checkout's converter and its runtime package (with every faction billboard) under DoomDaggerfall-build."""
    out = Path(r"D:\dev\DoomDaggerfall-build\quest-npcs")
    converter = out / "converter"
    subprocess.check_call(["dotnet", "build", str(REPO / "tools" / "dungeon_converter" / "DungeonConverter.csproj"), "-c", "Release", "-v", "q", "-o", str(converter),
                           f"-p:DungeonConverterBuildRoot={out / 'obj'}\\"], stdin=subprocess.DEVNULL)
    subprocess.check_call([str(converter / "DungeonConverter.exe"), "--runtime-assets", "--out", str(out / "ddruntime.pk3"), "--arena2", str(GAME / "DAGGER" / "ARENA2"),
                           "--dfu-fonts", str(REPO / "daggerfall-unity-master" / "Assets" / "Resources" / "Fonts")], stdin=subprocess.DEVNULL)
    print("runtime package", out / "ddruntime.pk3")


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def assemble(runtime):
    REVIEW.mkdir(parents=True, exist_ok=True)
    for name, source in (("uzdoom", BUILD / UZ_BUILD / "Release"), ("dfu", REPO / "daggerfall-unity-master" / "Builds" / "Windows64")):
        if (REVIEW / name).exists():
            shutil.rmtree(REVIEW / name)
        shutil.copytree(source, REVIEW / name, ignore=shutil.ignore_patterns("*.pdb", "*.ini", "*_BackUpThisFolder_ButDontShipItWithYourGame"))
    for extra in ("sndfile.dll", "soft_oal.dll", "fm_banks", "soundfonts"):
        source = STAGE / "uzdoom" / extra
        if source.is_dir():
            shutil.copytree(source, REVIEW / "uzdoom" / extra, dirs_exist_ok=True)
        elif source.exists():
            shutil.copy2(source, REVIEW / "uzdoom" / extra)
    plugins = REVIEW / "dfu" / "DaggerfallUnity_Data" / "Plugins" / "x86_64"
    plugins.mkdir(parents=True, exist_ok=True)
    shutil.copy2(BUILD / BRIDGE_BUILD / "Release" / "doomerfall_bridge.dll", plugins / "doomerfall_bridge.dll")
    (REVIEW / "dfu" / "Portable.txt").write_text("")
    install.isolate_registry(REVIEW / "dfu")
    if not (REVIEW / "data").exists():
        shutil.copytree(STAGE / "data", REVIEW / "data")
    if runtime:
        shutil.copy2(runtime, REVIEW / "data" / "ddruntime.pk3")
    shutil.copy2(BUILD / LAUNCHER_BUILD / "Release" / "doomerfall-launcher.exe", REVIEW / "doomerfall-launcher.exe")
    for pk3 in ("dfitems.pk3", "doomerfall-drla.pk3"):
        shutil.copy2(STAGE / pk3, REVIEW / pk3)
    subprocess.check_call([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(REVIEW / "doomerfall.pk3")])
    saves = REVIEW / "play" / "saves"
    saves.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SAVE, saves / "save18.zds")
    print("assembled", REVIEW)


def ddt_lumps(path):
    with open(path, "rb") as f:
        f.read(4)
        count = struct.unpack("<i", f.read(4))[0]
        heads = [(f.read(8).rstrip(b"\0").decode(), *struct.unpack("<II", f.read(8))) for _ in range(count)]
        return {name: zlib.decompress(f.read(packed)) if raw else b"" for name, raw, packed in heads}


def launch(name, extra_uz, extra_df, timeout, done, save=None, town=False):
    runs = REVIEW / "run"
    saves = runs / "saves"
    saves.mkdir(parents=True, exist_ok=True)
    shutil.copy2(save or SAVE, saves / "bugged.zds")  # a fresh copy each run
    uz_log, df_log, console, launcher = runs / f"{name}-uz.log", runs / f"{name}-df.log", runs / f"log-{name}.txt", runs / f"{name}-launcher.log"
    for path in (uz_log, df_log, console, launcher):
        path.unlink(missing_ok=True)
    data = REVIEW / "data"
    # -dfflow on both sides or neither: with it on Doom alone (town mode), Doom's flow hold never clears.
    uz = ["-noactivate"] + ([] if town else ["-dfflow"]) + ["-config", str(runs / f"{name}.ini"), "-savedir", str(saves), "-dfbridgelog", str(uz_log), "-nosound",
          "-ddtowncache", str(data / "cache"), "-ddconverter", str(data / "converter" / "DungeonConverter.exe"), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"),
          "+logfile", name, "+vid_fullscreen", "0", "+wipetype", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0",
          "+dd_debugmessages", "1"] + (["+map", "DDT07154"] if town else ["-loadgame", "bugged.zds"]) + extra_uz
    df = ["-dfsynctest" if town else "-dfflow", str(GAME / "DAGGER"), "-dfbridgelog", str(df_log), "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "360"] + extra_df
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
    inbox, handled, sent = runs / "qa" / "inbox.txt", set(), 0  # -ddqa: calm.zs's "QFREST x" lines press Rest, then close it
    while time.time() < end and proc.poll() is None:
        time.sleep(0.25)
        body = read(console)
        for line in body.splitlines() if "-ddqa" in extra_uz else ():
            if line.startswith("QFREST ") and line not in handled:
                handled.add(line)
                at = len(read(uz_log))
                with open(inbox, "a") as f:
                    f.write(f"r{sent} con netevent df_rest\n")
                for _ in range(32):
                    time.sleep(0.25)
                    if "rest: " in read(uz_log)[at:]:
                        break
                time.sleep(1.0)
                with open(inbox, "a") as f:
                    f.write(f"c{sent} con netevent df_rest\n")  # a second press closes Daggerfall's window
                sent += 1
        if done in body:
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
    return console, uz_log, df_log


def run(name, quest=None, kills=4, load=None, stay=False, town=False, turnin=None, remove=None, outdoor=False, wild=False, prompt=False, settask=None, teleport=False, use=None, away=False, fail=False, setup=None, gone=False, finish=0, hold=None, calm=False, house=None, leaderfirst=False, notarget=False):
    runs = REVIEW / "run"
    runs.mkdir(parents=True, exist_ok=True)
    harness = runs / f"{name}_harness.pk3"
    import zipfile
    with zipfile.ZipFile(harness, "w") as z:
        if teleport:
            z.writestr("zscript.txt", (HERE / "teleport.zs").read_text().replace("@LOAD@", "true" if load else "false").replace("@FAIL@", "true" if fail else "false").replace("@FINISH@", str(finish)).replace("@FAILSECONDS@", "90" if fail and "once" in fail else "60"))
            z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "QFTeleport" }\n')
        elif calm:
            z.writestr("zscript.txt", (HERE / "calm.zs").read_text())
            z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "QFCalm" }\n')
        elif outdoor:
            z.writestr("zscript.txt", (HERE / "outdoor.zs").read_text().replace("@WILD@", "true" if wild else "false").replace("@AWAY@", "true" if away else "false"))
            z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "QFOutdoor" }\n')
        elif quest:
            ddtown = ddt_lumps(REVIEW / "data" / "cache" / f"T{SPACE}.ddt")["DDTOWN"].decode()
            exit_row = next(l.split()[1:6] for l in ddtown.splitlines() if l.startswith("exit "))
            text = (HERE / "route.zs").read_text().replace("@EXIT@", ", ".join(exit_row)).replace("@KILLS@", str(kills)).replace("@STAY@", "40" if use else "8").replace("@MODE@", "dungeon" if town else "stay" if stay else "load" if load else "fresh").replace("@GONE@", "true" if gone else "false").replace("@HOUSE@", "true" if house else "false").replace("@LEADERFIRST@", "true" if leaderfirst else "false").replace("@NOTARGET@", "true" if notarget else "false")
            door = next(l.split() for l in ddt_lumps(REVIEW / "data" / "cache" / "T07154.ddt")["DDDOORS"].decode().splitlines() if l.startswith(f"0 {house} 0 " if house else "1 187853213"))
            text = text.replace("@DOOR@", ", ".join(door[3:8]))
            z.writestr("zscript.txt", text)
            z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "QFRoute" }\n')
        else:
            z.writestr("zscript.txt", (HERE / "harness.zs").read_text())
            z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "QFHarness" }\n')
    save = None
    if load:  # A copy, since this run's own autosaves can overwrite the file it loads.
        save = runs / f"{name}-loaded.zds"
        shutil.copy2(load, save)
    df = ["-dfquestfoetest"] + ([quest] if quest else []) + (["-dfquestturnin", turnin] if turnin else []) + (["-dfquestremove", remove] if remove else [])
    df += (["-dfquestprompt"] if prompt else []) + (["-dfquestset", settask] if settask else []) + (["-dfquestuse", use] if use else []) + (["-dfquestholdseconds", hold] if hold else [])
    df += os.environ.get("QF_EXTRA_DF", "").split()  # extra Daggerfall test flags from a wrapper (tools/quest_foe_changes)
    if calm:
        (runs / "qa").mkdir(exist_ok=True)
        (runs / "qa" / "inbox.txt").write_text("")
    uz_extra = os.environ.get("QF_EXTRA_UZ", "").split()  # extra Doom test flags from a wrapper (tools/bridge_noloss)
    console, uz_log, df_log = launch(name, ["-file", str(harness), "-ddmontest"] + uz_extra + (["-ddqa", str(runs / "qa")] if calm else []) + (["-dfsetuptest", setup] if setup else []) + ((["-dfquestmovefail"] + ([fail] if fail != "door" else [])) if fail else []), df, 260 if teleport else (420 if away else 300) if outdoor else 220 if quest else 110, "QFDONE", save, town or bool(house and not load))
    for line in read(console).splitlines():
        if line.startswith(("QF", "DDMON", "DDENC", "DDTRAVEL", "DDTRANSITION")) or any(k in line for k in FATAL):
            print(line[:400])
    if fail or teleport or calm:
        for line in read(uz_log).splitlines():
            if re.search(r"quest move|save \d+:|save: |transition \d+|rest: ", line):
                print("uz", line[:220])
    for line in read(df_log).splitlines():
        if re.search(r"monsters: (?!list)|questfoetest:|quest move|quest stand-in|quest: |foe .* calm|rest: Doom|items: list|items: use|piles: exterior|transition|cleared a screen fade|error|xception", line):
            print("df", line[:220])
    kinds = sorted({l[:150] for l in read(REVIEW / "dfu" / "PortableAppdata" / "Player.log").splitlines() if "Exception" in l})
    print("Player.log exception kinds:", len(kinds))
    for line in kinds[:5]:
        print("  ", line)


def full(name, guild=None, quest="N0C00Y12"):
    """The whole quest on foot from a fresh session outside Privateer's Hold (full.zs). Without --guild, a scout run that
    walks into a known building of the next town so Daggerfall logs that town's Mages Guild buildings."""
    runs = REVIEW / "run"
    runs.mkdir(parents=True, exist_ok=True)
    data = REVIEW / "data"
    doors = [l.split() for l in ddt_lumps(data / "cache" / "T07154.ddt")["DDDOORS"].decode().splitlines() if l.strip()]
    target = str(guild or 8325798)
    gdoor = next(d for d in doors if d[0] == "0" and d[1] == target)
    pdoor = next(d for d in doors if d[0] == "1" and d[1] == "187853213")
    import zipfile
    with zipfile.ZipFile(data / "privateershold_doors.pk3") as z:
        dexit = next(l.split()[1:6] for l in z.read("DDDUNGN").decode().splitlines() if l.startswith("exit"))
    interior = data / "cache" / f"T{target}.ddt"
    gexit = ["0.0"] * 5
    if interior.exists():
        gexit = next((l.split()[1:6] for l in ddt_lumps(interior)["DDTOWN"].decode().splitlines() if l.startswith("exit ")), gexit)
    print("guild door", gdoor, "guild exit", gexit, "dungeon door", pdoor[3:8], "dungeon exit", dexit)
    text = (HERE / "full.zs").read_text()
    for key, value in (("@GUILD@", gdoor[3:8]), ("@GEXIT@", gexit), ("@DOOR@", pdoor[3:8]), ("@DEXIT@", dexit)):
        text = text.replace(key, ", ".join(value))
    text = text.replace("@SCOUT@", "0" if guild else "1")
    harness = runs / f"{name}_harness.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", text)
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "QFFull" }\n')
    df = ["-dfquestfoetest", quest + ":offer", "-dfquestturnin", "_mondead_"]
    console, uz_log, df_log = launch(name, ["-file", str(harness), "-ddmontest"], df, 300, "QFDONE", None, True)
    for line in read(console).splitlines():
        if line.startswith(("QF", "DDMON")) or any(k in line for k in FATAL):
            print(line[:300])
    for line in read(df_log).splitlines():
        if re.search(r"questfoetest:|monsters: (?!list)|ui: |error|xception", line):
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
        print(label, "exit", code, "| DDMON lines", body.count("DDMON"), "| script errors", sum("Script error" in l for l in body.splitlines()),
              "| fatal", any(k in body for k in FATAL), "| E1M1 reached", "E1M1" in body)


ap = argparse.ArgumentParser()
ap.add_argument("command", choices=("runtime", "assemble", "run", "full", "check"))
ap.add_argument("--guild", type=int, help="with full: the Mages Guild's Doom space id (from a scout run's log)")
ap.add_argument("name", nargs="?", default="t")
ap.add_argument("--runtime", help="a ddruntime.pk3 to use instead of the find-NPC stage's")
ap.add_argument("--quest", help="a shipped quest to start in the building (route.zs instead of harness.zs)")
ap.add_argument("--kills", type=int, default=4, help="with --quest: one follower, then quest leaders")
ap.add_argument("--load", help="with --quest: an autosave from an earlier run to load instead of the Bugged save")
ap.add_argument("--town", action="store_true", help="with --quest: a fresh session in Privateer's Hold's town (no save); go into the dungeon, start the quest there, kill and count")
ap.add_argument("--stay", action="store_true", help="with --quest and --load: a save in a dungeon; kill, then only count")
ap.add_argument("--turnin", help="with --quest: the task after which the quest giver is used")
ap.add_argument("--remove", help="with --quest: a foe symbol to hide, as 'remove foe' does, once Doom has it")
ap.add_argument("--outdoor", action="store_true", help="with --quest and --town: stay in the town street; hurt then kill each ambush Imp")
ap.add_argument("--prompt", action="store_true", help="with --quest: press Yes on the quest's Yes/No prompt")
ap.add_argument("--use", help="with --quest: quest people (comma-separated) to Use once each when they are here")
ap.add_argument("--set", help="with --quest: a task to set 5 s after the quest starts")
ap.add_argument("--calm", action="store_true", help="with --quest: calm.zs, which hurts the quest's foe, then checks its calmed pack (idle, pass-through, immune to all but the punch)")
ap.add_argument("--teleport", action="store_true", help="with --quest: teleport.zs, which only watches Doom follow the quest's teleport")
ap.add_argument("--away", action="store_true", help="with --outdoor: step out of the town and back before using the piles")
ap.add_argument("--wild", action="store_true", help="with --outdoor: leave the town for the wilderness first")
ap.add_argument("--fail", nargs="?", const="door", choices=("door", "travel", "building", "travelonce", "dooronce", "timeoutonce"), help="with --teleport: Doom gets -dfquestmovefail (door: no door at the destination; travel: travel refused; building: into the house you are in, its conversion failing; travelonce/dooronce: only the first move fails, so a retry can arrive; timeoutonce: the first move gives up after 2 s), then one save; finishes 60 s in (90 s for the once modes)")
ap.add_argument("--gone", action="store_true", help="with --quest: route.zs destroys every corpse after the kills (a gone monster must stay gone)")
ap.add_argument("--finish", type=int, default=0, help="with --teleport --fail: from 30 s in, ask for this many quest leader kills, 5 s apart (is the quest still finishable?)")
ap.add_argument("--hold", help="with --teleport: Daggerfall gets -dfquestholdseconds S: its quest move hold runs out after S seconds (the timeout path)")
ap.add_argument("--house", help="with --quest: a fresh session in Privateer's Hold's town (no save) that walks into this town building (its door id, e.g. 8325798, a House2) and starts the quest there; with --load, a save inside that building")
ap.add_argument("--leaderfirst", action="store_true", help="with --quest: the first kill is a quest leader, not a follower (its followers live on)")
ap.add_argument("--notarget", action="store_true", help="with --house: monsters cannot target the tester, so the pack stays idle")
ap.add_argument("--setup", help="Doom gets -dfsetuptest MS: every map's setup waits this long (a slow arrival setup)")
args = ap.parse_args()
if args.command == "runtime":
    runtime_package()
elif args.command == "assemble":
    assemble(args.runtime)
elif args.command == "run":
    run(args.name, args.quest, args.kills, args.load, args.stay, args.town, args.turnin, args.remove, args.outdoor, args.wild, args.prompt, args.set, args.teleport, args.use, args.away, args.fail, args.setup, args.gone, args.finish, args.hold, args.calm, args.house, args.leaderfirst, args.notarget)
elif args.command == "full":
    full(args.name, args.guild)
else:
    check()
