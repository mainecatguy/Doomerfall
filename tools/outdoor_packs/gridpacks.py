"""Outdoor grid packs (run 20261205-174224): paired tests at Privateer's Hold with one test pack.

assemble        review\\outdoor-gridpacks from this worktree's UZDoom, Daggerfall Unity, bridge and launcher builds, with
                the data and mod packages of review\\batch36-stage.
run NAME MODE   MODE wild | town (fresh start) or load | dead (resume the autosave given by --save). gridpacks.zs logs
                the pack's state; Daggerfall's -dfgridpacktest places the pack and moves the clock. Autosaves are copied
                to run\\NAME-save-N.zds in the order they were made.
suite PREFIX    the whole suite in order (SUITE), outputs in run\\PREFIX-NAME.txt.
play            writes play.bat (visible windows, no harness, the real grid).
check           DOOM.WAD E1M1 stock and with the DRLA set (no script errors), and -norun exits 1337.
"""
import argparse
import os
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

REVIEW = Path(os.environ.get("GP_REVIEW", r"D:\dev\DoomDaggerfall-loop\review\outdoor-gridpacks"))  # townnight.py sets it
FROM = Path(r"D:\dev\DoomDaggerfall-loop\review\batch36-stage")
BUILD = Path(r"D:\dev\DoomDaggerfall-build")
UZBUILD = BUILD / "uzdoom-outdoorpacks"
BRIDGE = BUILD / "gridpacks-bridge" / "Release" / "doomerfall_bridge.dll"
LAUNCHER = BUILD / "gridpacks-launcher" / "Release" / "doomerfall-launcher.exe"
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
DATA = ("ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3")
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map", "_harness.pk3:zscript.txt")


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def assemble():
    REVIEW.mkdir(parents=True, exist_ok=True)
    for name in ("uzdoom", "dfu"):
        if (REVIEW / name).exists():
            shutil.rmtree(REVIEW / name)
    shutil.copytree(UZBUILD / "Release", REVIEW / "uzdoom", ignore=shutil.ignore_patterns("*.pdb", "*.ini", "*.lib", "*.exp"))
    for pk3 in UZBUILD.glob("*.pk3"):
        shutil.copy2(pk3, REVIEW / "uzdoom" / pk3.name)
    shutil.copytree(REPO / "daggerfall-unity-master" / "Builds" / "Windows64", REVIEW / "dfu", ignore=shutil.ignore_patterns("*.pdb", "*_BackUpThisFolder_ButDontShipItWithYourGame"))
    plugins = REVIEW / "dfu" / "DaggerfallUnity_Data" / "Plugins" / "x86_64"
    plugins.mkdir(parents=True, exist_ok=True)
    shutil.copy2(BRIDGE, plugins / "doomerfall_bridge.dll")
    (REVIEW / "dfu" / "Portable.txt").write_text("")
    install.isolate_registry(REVIEW / "dfu")
    if not (REVIEW / "data").exists():
        shutil.copytree(FROM / "data", REVIEW / "data")
    shutil.copy2(LAUNCHER, REVIEW / "doomerfall-launcher.exe")
    for name in ("dfitems.pk3", "doomerfall-drla.pk3"):
        shutil.copy2(FROM / name, REVIEW / name)
    subprocess.check_call([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(REVIEW / "doomerfall.pk3")])
    print("assembled", REVIEW)


def command_for(name, mode, runs, save, demo, dest=None):
    data = REVIEW / "data"
    harness = runs / f"{name}_harness.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", (HERE / "gridpacks.zs").read_text().replace("@MODE@", mode))
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "GPHarness" }\n')
    uz = ["-noactivate", "-config", str(runs / f"{name}.ini"), "-savedir", str(runs / "saves"), "-dfbridgelog", str(runs / f"{name}-uz.log"), "-nosound",
          "-ddtowncache", str(data / "cache"), "-ddconverter", str(data / "converter" / "DungeonConverter.exe"), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"),
          "+logfile", name, "+vid_fullscreen", "0", "+wipetype", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0",
          "+dd_debugmessages", "1", "+map", "DDT07154"]
    if dest:
        uz += ["-dfuitest", "1"]
    if not demo:
        uz += ["-file", str(harness)] + (["-dfloadtest", f"resume:{save}"] if save else [])
    df = ["-dfsynctest", str(GAME / "DAGGER"), "-dfbridgelog", str(runs / f"{name}-df.log"), "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "360"]
    if not demo:
        df += ["-dfgridpacktest", {"dead": "load", "walk": "wild", "fight": "herd", "lose": "herd"}.get(mode, mode)] + (["-dftraveltest", dest] if dest else [])
        df += ["-dfarealevel", "30"] if mode == "many" else []
    command = [str(REVIEW / "doomerfall-launcher.exe"), "--minimized", "--nodraw", "--uzdoom", str(REVIEW / "uzdoom" / "uzdoom.exe"),
               "--dfu", str(REVIEW / "dfu" / "DaggerfallUnity.exe"), "--iwad", str(GAME / "wads" / "DOOM2.WAD"), "--uzdoom-cwd", str(runs), "--log", str(runs / f"{name}-launcher.log")]
    for mod in [MODS / n for n in DRLA] + [data / n for n in DATA] + [REVIEW / "dfitems.pk3", REVIEW / "doomerfall.pk3", REVIEW / "doomerfall-drla.pk3"]:
        command += ["--mod", str(mod)]
    for arg in uz:
        command += ["--uzdoom-arg", arg]
    for arg in df:
        command += ["--dfu-arg", arg]
    return command


def run(name, mode, save, dest=None):
    runs = REVIEW / "run"
    saves = runs / "saves"
    saves.mkdir(parents=True, exist_ok=True)
    resume = None
    if save:
        resume = runs / f"{name}-resume.zds"
        shutil.copy2(runs / save, resume)
    for old in saves.glob("auto*.zds"):
        old.unlink()
    for suffix in ("-uz.log", "-df.log", "-launcher.log"):
        (runs / f"{name}{suffix}").unlink(missing_ok=True)
    console = runs / f"log-{name}.txt"
    console.unlink(missing_ok=True)
    timeout = 330 if dest else 230
    command = [sys.executable, QUIET, "--timeout", str(timeout), "--"] + command_for(name, mode, runs, resume, False, dest)
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    reason, end, copied = "timeout", time.time() + timeout + 3, []
    while time.time() < end and proc.poll() is None:
        time.sleep(0.5)
        for auto in sorted(saves.glob("auto*.zds"), key=lambda p: p.stat().st_mtime):
            key = (auto.name, auto.stat().st_mtime)
            if key not in copied and time.time() - auto.stat().st_mtime > 2:
                copied.append(key)
                shutil.copy2(auto, runs / f"{name}-save-{len(copied)}.zds")
        body = read(console)
        if "GPDONE" in body:
            reason = "harness finished"
            time.sleep(3)
            break
        if any(k in body for k in FATAL):
            reason = "fatal"
            break
    if proc.poll() is None:
        subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc.wait()
    print("stopped:", reason, "saves:", len(copied))
    for line in read(console).splitlines():
        if line.startswith(("GP", "DDENC outdoor")) or any(k in line for k in FATAL):
            print(line[:300])
    for line in read(runs / f"{name}-df.log").splitlines():
        if re.search(r"encounters: outdoor|monsters: death|ledger written|xception", line):
            print("df", line[:300])
    for line in read(REVIEW / "dfu" / "PortableAppdata" / "Player.log").splitlines():
        if "gridpacktest:" in line or "traveltest:" in line or "Exception" in line:
            print("player.log", line[:200])


def play():
    runs = REVIEW / "play"
    (runs / "saves").mkdir(parents=True, exist_ok=True)
    command = [c for c in command_for("play", "wild", runs, None, True) if c not in ("--minimized", "--nodraw")]
    bat = REVIEW / "play.bat"
    bat.write_text("\r\n".join(["@echo off", subprocess.list2cmdline(command), ""]))
    print("wrote", bat)


def check():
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
        body = out.stdout + out.stderr + read(log)
        errors = len(re.findall(r"Script error|ZScript error|VM execution aborted", body))
        print(label, "exit", out.returncode, "script errors", errors, "E1M1 loaded", "E1M1" in body, "fatal", any(k in body for k in FATAL))
    code = subprocess.call([sys.executable, QUIET, "--timeout", "25", "--", str(uz), "-iwad", str(GAME / "wads" / "DOOM.WAD"), "-norun", "-nosound", "-config", str(runs / "check-norun.ini")])
    print("norun exit", code)


SUITE = [("wild", "wild", None, None), ("partload", "load", "wild-save-2.zds", None), ("dead2", "dead", "wild-save-3.zds", None),
         ("dead1", "dead", "partload-save-1.zds", None), ("town", "town", None, None), ("walk", "walk", None, None), ("lose", "lose", None, None),
         ("herd", "herd", None, None), ("fight", "fight", None, None), ("realtown", "realtown", None, "111,159")]


def suite(prefix):
    """Every run in SUITE in order, each one's output in run\\PREFIX-NAME.txt."""
    for name, mode, save, dest in SUITE:
        out = REVIEW / "run" / f"{prefix}-{name}.txt"
        cmd = [sys.executable, __file__, "run", name, mode] + (["--save", save] if save else []) + (["--dest", dest] if dest else [])
        with open(out, "w") as f:
            subprocess.call(cmd, stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
        print("ran", name, "->", out)


ap = argparse.ArgumentParser()
ap.add_argument("command", choices=("assemble", "run", "play", "check", "suite"))
ap.add_argument("name", nargs="?", default="wild")
ap.add_argument("mode", nargs="?", default="wild", choices=("wild", "town", "load", "dead", "walk", "herd", "fight", "lose", "real", "realtown", "many"))
ap.add_argument("--dest", help="with realtown: the map pixel X,Y to fast travel to")
ap.add_argument("--save", help="with load or dead: a saved file in run\\ to resume")
args = ap.parse_args()
if args.command == "assemble":
    assemble()
elif args.command == "run":
    run(args.name, args.mode, args.save, args.dest)
elif args.command == "suite":
    suite(args.name)
elif args.command == "play":
    play()
else:
    check()
