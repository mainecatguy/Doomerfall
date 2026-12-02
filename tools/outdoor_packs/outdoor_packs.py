"""Outdoor monster packs: paired runs in Privateer's Hold's town (at night) and the wilderness south of it.

assemble   builds review\\outdoor-packs from this lane's UZDoom and Daggerfall Unity builds, with the bridge DLL, launcher,
           data and mod packages of review\\quest-foes (the bridge's layout is unchanged by this lane).
run NAME [--wild] [--load]
           a fresh town session (-dfsynctest, +map DDT07154). Daggerfall's -dfoutdoorpacktest makes the next outdoor
           encounter roll certain and moves the clock to a night spawn window; packs.zs counts the pack, autosaves
           mid-fight, kills it and checks Doom's rest rule. --wild leaves the town first. --load resumes the newest
           autosave of an earlier run instead (-dfloadtest) and counts what came back.
play [--wild] writes the owner's demo, play.bat (play-wild.bat): the same start, visible windows, no harness.
check      DOOM.WAD E1M1 stock and with the DRLA set: no script errors, and -norun exits 1337.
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
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "scripts" / "play"))
argv, sys.argv = sys.argv, sys.argv[:1]
import install  # noqa: E402  (only for its registry isolation)
sys.argv = argv

REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\outdoor-packs")
FROM = Path(r"D:\dev\DoomDaggerfall-loop\review\quest-foes")
UZBUILD = REPO.parent / "DoomDaggerfall-build" / "uzdoom"
LANEBUILD = REPO.parent / "DoomDaggerfall-build"
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
DATA = ("ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3")
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map", "_harness.pk3:zscript.txt, line")


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def assemble():
    REVIEW.mkdir(parents=True, exist_ok=True)
    for name in ("uzdoom", "dfu"):
        if (REVIEW / name).exists():
            shutil.rmtree(REVIEW / name)
    shutil.copytree(FROM / "uzdoom", REVIEW / "uzdoom", ignore=shutil.ignore_patterns("*.ini"))
    shutil.copytree(UZBUILD / "Release", REVIEW / "uzdoom", dirs_exist_ok=True, ignore=shutil.ignore_patterns("*.pdb", "*.ini"))
    for pk3 in UZBUILD.glob("*.pk3"):
        shutil.copy2(pk3, REVIEW / "uzdoom" / pk3.name)
    shutil.copytree(REPO / "daggerfall-unity-master" / "Builds" / "Windows64", REVIEW / "dfu", ignore=shutil.ignore_patterns("*.pdb", "*_BackUpThisFolder_ButDontShipItWithYourGame"))
    plugins = REVIEW / "dfu" / "DaggerfallUnity_Data" / "Plugins" / "x86_64"
    plugins.mkdir(parents=True, exist_ok=True)
    shutil.copy2(LANEBUILD / "bridge" / "Release" / "doomerfall_bridge.dll", plugins / "doomerfall_bridge.dll")
    (REVIEW / "dfu" / "Portable.txt").write_text("")
    install.isolate_registry(REVIEW / "dfu")
    if not (REVIEW / "data").exists():
        shutil.copytree(FROM / "data", REVIEW / "data")
    shutil.copy2(LANEBUILD / "launcher" / "Release" / "doomerfall-launcher.exe", REVIEW / "doomerfall-launcher.exe")
    for name in ("dfitems.pk3", "doomerfall-drla.pk3"):
        shutil.copy2(FROM / name, REVIEW / name)
    subprocess.check_call([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(REVIEW / "doomerfall.pk3")])
    print("assembled", REVIEW)


def run(name, wild, load, demo=False):
    runs = REVIEW / ("play" if demo else "run")
    saves = runs / "saves"
    saves.mkdir(parents=True, exist_ok=True)
    autosaves = sorted(saves.glob("auto*.zds"), key=lambda p: p.stat().st_mtime)
    if load and not autosaves:
        sys.exit("no autosave from an earlier run")
    resume = None
    if load:  # a copy, since this run's own autosaves could overwrite it
        resume = runs / f"{name}-resume.zds"
        shutil.copy2(autosaves[-1], resume)
    else:
        for old in autosaves:
            old.unlink()
    harness = runs / f"{name}_harness.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", (HERE / "packs.zs").read_text().replace("@WILD@", "true" if wild and not load else "false").replace("@LOAD@", "true" if load else "false"))
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "QPHarness" }\n')
    uz_log, df_log, console, launcher = runs / f"{name}-uz.log", runs / f"{name}-df.log", runs / f"log-{name}.txt", runs / f"{name}-launcher.log"
    for path in (uz_log, df_log, console, launcher):
        path.unlink(missing_ok=True)
    data = REVIEW / "data"
    uz = ["-noactivate", "-config", str(runs / f"{name}.ini"), "-savedir", str(saves), "-dfbridgelog", str(uz_log), "-nosound",
          "-ddtowncache", str(data / "cache"), "-ddconverter", str(data / "converter" / "DungeonConverter.exe"), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"),
          "+logfile", name, "+vid_fullscreen", "0", "+wipetype", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0",
          "+dd_debugmessages", "1", "+map", "DDT07154"] + ([] if demo else ["-file", str(harness)]) + (["-dfloadtest", f"resume:{resume}"] if load else [])
    df = ["-dfsynctest", str(GAME / "DAGGER"), "-dfbridgelog", str(df_log), "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "360"]
    df += [] if load else ["-dfoutdoorpacktest"] + (["wild"] if wild else [])
    timeout = 240
    command = [sys.executable, QUIET, "--timeout", str(timeout), "--", str(REVIEW / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
               "--uzdoom", str(REVIEW / "uzdoom" / "uzdoom.exe"), "--dfu", str(REVIEW / "dfu" / "DaggerfallUnity.exe"), "--iwad", str(GAME / "wads" / "DOOM2.WAD"),
               "--uzdoom-cwd", str(runs), "--log", str(launcher)]
    for mod in [MODS / n for n in DRLA] + [data / n for n in DATA] + [REVIEW / "dfitems.pk3", REVIEW / "doomerfall.pk3", REVIEW / "doomerfall-drla.pk3"]:
        command += ["--mod", str(mod)]
    for arg in uz:
        command += ["--uzdoom-arg", arg]
    for arg in df:
        command += ["--dfu-arg", arg]
    if demo:  # writes the owner's play.bat: visible windows, no harness, no time limit
        command = [c for c in command[command.index("--") + 1:] if c not in ("--minimized", "--nodraw")]
        bat = REVIEW / ("play-wild.bat" if wild else "play.bat")
        bat.write_text(chr(10).join(["@echo off", "mkdir %~dp0play 2>nul", subprocess.list2cmdline(command), ""]))
        print("wrote", bat)
        return
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    reason, end = "timeout", time.time() + timeout + 3
    while time.time() < end and proc.poll() is None:
        time.sleep(0.25)
        body = read(console)
        if "QPDONE" in body:
            reason = "harness finished"
            time.sleep(2)
            break
        if any(k in body for k in FATAL):
            reason = "fatal"
            break
    if proc.poll() is None:
        subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc.wait()
    print("stopped:", reason)
    for line in read(console).splitlines():
        if line.startswith(("QP", "DDENC outdoor", "DDENC placer", "DDENC timing", "DDMON died")) or any(k in line for k in FATAL):
            print(line[:300])
    for line in read(df_log).splitlines():
        if re.search(r"encounters: |monsters: (outdoor|death|ledger)|error|xception", line):
            print("df", line[:260])
    for line in read(REVIEW / "dfu" / "PortableAppdata" / "Player.log").splitlines():
        if "outdoorpacktest: clock" in line or "Exception" in line:
            print("player.log", line[:200])


def check():
    """DOOM.WAD E1M1 stock and with the DRLA set: nothing here is active without a Daggerfall map."""
    uz = REVIEW / "uzdoom" / "uzdoom.exe"
    runs = REVIEW / "run"
    runs.mkdir(parents=True, exist_ok=True)
    for label, mods in (("stock", []), ("drla", [str(MODS / n) for n in DRLA])):
        log = runs / f"check-{label}.txt"
        log.unlink(missing_ok=True)
        args = ["-iwad", str(GAME / "wads" / "DOOM.WAD"), "-config", str(runs / f"check-{label}.ini"), "+map", "E1M1", "+logfile", str(log),
                "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0"] + (["-file"] + mods if mods else [])
        out = subprocess.run([sys.executable, QUIET, "--timeout", "25", "--cwd", str(runs), "--", str(uz), "-stdout"] + args,
                             stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace")
        code, body = out.returncode, out.stdout + out.stderr + read(log)
        log.write_text(body)
        errors = len(re.findall(r"Script error|ZScript error|VM execution aborted", body))
        print(label, "exit", code, "script errors", errors, "E1M1 loaded", "E1M1" in body or "Hangar" in body, "fatal", any(k in body for k in FATAL))
    code = subprocess.call([sys.executable, QUIET, "--timeout", "25", "--", str(uz), "-iwad", str(GAME / "wads" / "DOOM.WAD"), "-norun", "-nosound", "-config", str(runs / "check-norun.ini")])
    print("norun exit", code)


ap = argparse.ArgumentParser()
ap.add_argument("command", choices=("assemble", "run", "play", "check"))
ap.add_argument("name", nargs="?", default="town")
ap.add_argument("--wild", action="store_true")
ap.add_argument("--load", action="store_true")
args = ap.parse_args()
if args.command == "assemble":
    assemble()
elif args.command == "run":
    run(args.name, args.wild, args.load)
elif args.command == "play":
    run("play", args.wild, False, demo=True)
else:
    check()
