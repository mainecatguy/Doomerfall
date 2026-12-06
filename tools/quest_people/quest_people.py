"""Quests that send the player to people (questsfull 1): played in paired runs with a route through real doors.

usage: quest_people.py assemble | plan NAME --quest Q | route NAME --quest Q --load SAVE --steps STEPS [...] | check

assemble  REVIEW gets this checkout's UZDoom, bridge and launcher (QP_BUILD, default the lane's ../DoomDaggerfall-build),
          Daggerfall Unity build, converter and runtime package, laid out by quest_foes.py's assemble.
plan      the Bugged save (The Woodwing Residence, town map DDT08733). Daggerfall's -dfquestfoetest Q:remote starts the
          shipped quest unchanged, an NPC of the house its giver; -dfquestplaces logs where each of its building Places
          is in Doom's door numbering. The route then leaves the house (the town map autosaves) and stops. With --go
          PLACE, it also travels to the town of that Place (real fast travel, -dftraveltest quest:Q:PLACE) and stops on
          that town map (its autosave).
route     loads SAVE (an autosave of plan) and plays STEPS, space separated: P:_sym_ in through the door of the building
          the quest chose for Place _sym_ (read from the plan's log), H in through The Woodwing Residence's door, X out
          of the building, W:n wait n seconds, T travel home (-dftraveltest --home/day). --use names quest people
          Daggerfall uses as Doom's Use does once they stand where the player is; --turnin TASK[+_item_] uses the giver
          after TASK; --prompt answers a Yes/No prompt with Yes.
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
REVIEW = Path(os.environ.get("QP_REVIEW", r"D:\dev\DoomDaggerfall-loop\review\quests-people"))
if "--review" in sys.argv:  # the same as QP_REVIEW (another lane's demo folder)
    REVIEW = Path(sys.argv[sys.argv.index("--review") + 1])
    del sys.argv[sys.argv.index("--review"):sys.argv.index("--review") + 2]
STAGE = Path(r"D:\dev\DoomDaggerfall-loop\review\findnpc-stage")
SAVE = STAGE / "run" / "saves" / "save18.zds"
BUILD = Path(os.environ.get("QP_BUILD", str(REPO.parent / "DoomDaggerfall-build")))
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
DATA = ("ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3")
HOME_SPACE = 9942604  # The Woodwing Residence
SPACE_BASE, SPACE_PER_GROUP = 1000000, 1024  # SiteExport.cs: a town map DDTnnnnn's buildings are SpaceBase + nnnnn * 1024 + index
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map", "_harness.pk3:zscript.txt, line")


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def ddt_lumps(path):
    with open(path, "rb") as f:
        f.read(4)
        count = struct.unpack("<i", f.read(4))[0]
        heads = [(f.read(8).rstrip(b"\0").decode(), *struct.unpack("<II", f.read(8))) for _ in range(count)]
        return {name: zlib.decompress(f.read(packed)) if raw else b"" for name, raw, packed in heads}


def town_doors(town_map):
    for path in sorted((REVIEW / "data" / "cache").glob("T*.ddt")):
        try:
            lumps = ddt_lumps(path)
        except Exception:
            continue
        if f"map {town_map}" in lumps.get("DDTOWN", b"").decode():
            return [l.split() for l in lumps.get("DDDOORS", b"").decode().splitlines() if l.strip()]
    raise SystemExit(f"{town_map} is not in the cache")


def door_of(town_map, space):
    for d in town_doors(town_map):
        if d[0] == "0" and int(d[1]) == space:
            return d[3:8]
    raise SystemExit(f"no door to space {space} on {town_map}")


def assemble():
    os.environ.update(QF_REVIEW=str(REVIEW), QF_UZ=str(BUILD / "uzdoom"), QF_BRIDGE=str(BUILD / "bridge"), QF_LAUNCHER=str(BUILD / "launcher"))
    tools = BUILD / "questpeople"
    converter = tools / "converter"
    subprocess.check_call(["dotnet", "build", str(REPO / "tools" / "dungeon_converter" / "DungeonConverter.csproj"), "-c", "Release", "-v", "q", "-o", str(converter),
                           f"-p:DungeonConverterBuildRoot={tools / 'obj'}\\"], stdin=subprocess.DEVNULL)
    runtime = tools / "ddruntime.pk3"
    subprocess.check_call([str(converter / "DungeonConverter.exe"), "--runtime-assets", "--out", str(runtime), "--arena2", str(GAME / "DAGGER" / "ARENA2"),
                           "--dfu-fonts", str(REPO / "daggerfall-unity-master" / "Assets" / "Resources" / "Fonts")], stdin=subprocess.DEVNULL)
    sys.path.insert(0, str(REPO / "tools" / "quest_foes"))
    sys.argv = sys.argv[:1] + ["assemble"]
    import quest_foes  # noqa: F401  (its own command line runs its assemble on import)
    shutil.copy2(runtime, REVIEW / "data" / "ddruntime.pk3")
    shutil.copytree(converter, REVIEW / "data" / "converter", dirs_exist_ok=True)


def launch(name, ops, doors, extra_uz, extra_df, timeout, save):
    runs = REVIEW / "run"
    saves = runs / "saves"
    saves.mkdir(parents=True, exist_ok=True)
    shutil.copy2(save, saves / "start.zds")  # a fresh copy: the run's own autosaves can overwrite the file it loads
    text = (HERE / "people.zs").read_text().replace("@OPS@", ", ".join(map(str, ops))).replace("@DOORS@", ", ".join(doors) or "0")
    harness = runs / f"{name}_harness.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", text)
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "QPRoute" }\n')
    uz_log, df_log, console, launcher = runs / f"{name}-uz.log", runs / f"{name}-df.log", runs / f"log-{name}.txt", runs / f"{name}-launcher.log"
    for path in (uz_log, df_log, console, launcher):
        path.unlink(missing_ok=True)
    data = REVIEW / "data"
    uz = ["-noactivate", "-dfflow", "-config", str(runs / f"{name}.ini"), "-savedir", str(saves), "-dfbridgelog", str(uz_log), "-nosound",
          "-ddtowncache", str(data / "cache"), "-ddconverter", str(data / "converter" / "DungeonConverter.exe"), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"),
          "+logfile", name, "+vid_fullscreen", "0", "+wipetype", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0",
          "+dd_debugmessages", "1", "-loadgame", "start.zds", "-file", str(harness), "-ddmontest", "-dfuitest", "1", "+dd_ui_test_hold", "1"] + extra_uz
    df = ["-dfflow", str(GAME / "DAGGER"), "-dfbridgelog", str(df_log), "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "360", "-dfquestplaces"] + extra_df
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
        if "QPDONE" in body or "QPFAIL" in body:
            reason = "route finished"
            time.sleep(3)
            break
        if any(k in body for k in FATAL):
            reason = "fatal"
            break
    if proc.poll() is None:
        subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc.wait()
    print(f"stopped: {reason} after {time.time() - started:.0f} s")
    newest = max((p for p in saves.glob("*-auto*.zds") if p.stat().st_mtime > started), key=lambda p: p.stat().st_mtime, default=None)
    if newest:  # keep it under a name: later runs overwrite the autosave slots
        kept = runs / f"{name}-last.zds"
        shutil.copy2(newest, kept)
        print("newest autosave kept as", kept)
    for line in read(console).splitlines():
        if line.startswith("QP") or any(k in line for k in FATAL):
            print(line[:300])
    for line in read(df_log).splitlines():
        if re.search(r"questplaces: (?!player)|questfoetest: (?!.*running: |.*complete: )|questfoetest: \S+ complete|npcs: quest npc|quest stand-in|traveltest:|error|xception", line):
            print("df", line[:300])
    last = [l for l in read(df_log).splitlines() if re.search(r"questfoetest: \S+ (running|complete): ", l)]
    if last:
        print("df last state:", last[-1][:400])


def places(plan_log):
    """{place symbol: (map id, location, index)} from a plan run's -dfquestplaces lines."""
    found = {}
    for line in read(plan_log).splitlines():
        m = re.search(r"questplaces: \S+ (\S+) map (\d+) \((.*?)\) building (\d+) index (-?\d+)", line)
        if m:
            found[m.group(1)] = (int(m.group(2)), m.group(3), int(m.group(5)))
    return found


def extra_df():
    """Options plan and route share (questsfull 4): Yes on prompts, tasks set, inventory Use and drop."""
    df = ["-dfquestprompt"] if args.prompt else []
    if args.set:
        df += ["-dfquestset", args.set]
    if args.inv:
        df += ["-dfquestinv", args.inv]
    return df


def plan(name):
    ops, df = ([2, args.hold] if args.hold else [2, 20, 3, 0, 2, args.out]), ["-dfquestfoetest", f"{args.quest}:remote"]
    if args.place_line:
        df += ["-dfquestplace", args.place_line]
    df += extra_df()
    if args.go:
        ops = [2, 20, 3, 0, 2, 5, 4, 0, 2, 20]
        df += ["-dftraveltest", f"quest:{args.quest}:{args.go}"]
    launch(name, ops, [], [], df, 420 if args.go else 200, SAVE)


def route(name):
    known = places(REVIEW / "run" / f"{args.plan}-df.log")
    ops, doors = [], []
    for step in args.steps.split():
        if step.startswith("P:"):
            symbol = step[2:]
            sym = next((k for k in known if k.strip("_") == symbol.strip("_")), None)
            if sym is None:
                raise SystemExit(f"{symbol} is not among the plan's places {sorted(known)}")
            town = args.town or "DDT08733"
            space = SPACE_BASE + int(town[3:]) * SPACE_PER_GROUP + known[sym][2]
            doors += door_of(town, space)
            print(f"{symbol}: {known[sym][1]} index {known[sym][2]} -> space {space} on {town}")
            ops += [1, len(doors) // 5 - 1]
        elif step == "D":  # the dungeon door (DDDOORS kind 1) on --town
            doors += next(d[3:8] for d in town_doors(args.town) if d[0] == "1")
            ops += [1, len(doors) // 5 - 1]
        elif step == "H":
            doors += door_of("DDT08733", HOME_SPACE)
            ops += [1, len(doors) // 5 - 1]
        elif step == "X":
            ops += [3, 0]
        elif step.startswith("W:"):
            ops += [2, int(step[2:])]
        elif step == "C":  # count the quest people Doom drew here
            ops += [6, 0]
        elif step == "T":
            ops += [4, 0]
        else:
            raise SystemExit("unknown step " + step)
    ops += [5, 0]
    df = ["-dfquestfoetest", f"{args.quest}:remote"]
    if args.place_line:
        df += ["-dfquestplace", args.place_line]
    if args.use:
        df += ["-dfquestuse", args.use]
    if args.turnin:
        df += ["-dfquestturnin", args.turnin]
    df += extra_df()
    if args.night:  # DoomerfallNpcs' test hook: the clock is set to 23:00 (shops and houses closed)
        df += ["-dfnpcreport", "-dfnpcnight"]
    if "T" in args.steps.split():
        df += ["-dftraveltest", args.home + "/day"]
    launch(name, ops, doors, [], df, args.timeout, Path(args.load))


def guild(name):
    """A guild quest from the guild's real offer to the reward: quest_foes.py full (N0C00Y12 from the Mages Guild of the
    town next to Privateer's Hold, Doom space 8325824: index 128, the GuildHall the offer test logs), run on this folder's build."""
    out = REVIEW / "run" / f"{name}-out.txt"
    with open(out, "w") as f:
        subprocess.call([sys.executable, str(REPO / "tools" / "quest_foes" / "quest_foes.py"), "full", name, "--guild", "8325824"],
                        env=dict(os.environ, QF_REVIEW=str(REVIEW)), stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    for line in read(out).splitlines():
        if re.search(r"QFDONE|QFFAIL|stopped|questfoetest: (started|turn|could|\S+ complete)|offer|guild window|Guild|xception", line):
            print(line[:260])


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
ap.add_argument("command", choices=("assemble", "plan", "route", "guild", "check"))
ap.add_argument("name", nargs="?", default="p")
ap.add_argument("--quest", default="A0C01Y09")
ap.add_argument("--go", help="with plan: a Place whose town to travel to after leaving the house")
ap.add_argument("--plan", default="plan", help="with route: the plan run's name (its log holds the places)")
ap.add_argument("--load", help="with route: the save to load")
ap.add_argument("--steps", default="")
ap.add_argument("--town", help="with route: the town map P: doors are on (default the home town DDT08733)")
ap.add_argument("--place-line", help='Daggerfall gets -dfquestplace: e.g. "_store_ local house2" for a town without the building type')
ap.add_argument("--night", action="store_true", help="with route: Daggerfall's clock goes to 23:00 at the start")
ap.add_argument("--use")
ap.add_argument("--turnin")
ap.add_argument("--prompt", action="store_true")
ap.add_argument("--set", help="Daggerfall gets -dfquestset: tasks set 5 s after the quest starts")
ap.add_argument("--inv", help="Daggerfall gets -dfquestinv: use:_item_ / drop:_item_ in its inventory window (DoomerfallQuestInventoryTest)")
ap.add_argument("--hold", type=int, help="with plan: seconds to wait in the house instead of leaving it")
ap.add_argument("--out", type=int, default=15, help="with plan: seconds to wait on the street after leaving the house")
ap.add_argument("--home", default="259,198", help="the home town's map pixel, for T")
ap.add_argument("--timeout", type=int, default=300)
args = ap.parse_args()
{"assemble": assemble, "check": check}.get(args.command, lambda: None)()
if args.command == "guild":
    guild(args.name)
if args.command == "plan":
    plan(args.name)
elif args.command == "route":
    route(args.name)
