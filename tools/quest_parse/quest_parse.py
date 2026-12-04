"""Parses every shipped quest script inside the paired build (Daggerfall Unity's -dfquestparsetest), minimized.

usage: quest_parse.py assemble | run NAME [--town | --map DDTnnnnn] [--passes N]
assemble  makes REVIEW from review/quests-full's data, save and generated packages, with this checkout's Daggerfall Unity
          player build, doomerfall.pk3, and batch26's UZDoom, bridge and launcher (QP_BUILD names another build folder).
run       loads the "Bugged" save (Daggerfall Unity places it inside the Sacred Altar of Kynareth, a small temple location
          in region Daggerfall), or with --town starts a fresh session in Privateer's Hold's town (DDT07154), or with
          --map in another generated town (DDT09183 is the City of Daggerfall). Once the HUD is up, Daggerfall parses every quest script in
          StreamingAssets/Quests from there and takes C0B00Y03 through the guild offer path. Prints the
          "questparsetest:" lines of the Daggerfall bridge log.
"""
import argparse
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "scripts" / "play"))
argv, sys.argv = sys.argv, sys.argv[:1]
import install  # noqa: E402  (only for its registry isolation)
sys.argv = argv
import os  # noqa: E402

REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\quest-parse")
SOURCE = Path(r"D:\dev\DoomDaggerfall-loop\review\quests-full")
BUILD = Path(r"D:\dev\DoomDaggerfall-build") / os.environ.get("QP_BUILD", "batch26")
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
DATA = ("ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3")
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map")


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def assemble():
    REVIEW.mkdir(parents=True, exist_ok=True)
    for name, source in (("uzdoom", SOURCE / "uzdoom"), ("dfu", REPO / "daggerfall-unity-master" / "Builds" / "Windows64")):
        if (REVIEW / name).exists():
            shutil.rmtree(REVIEW / name)
        shutil.copytree(source, REVIEW / name, ignore=shutil.ignore_patterns("*.pdb", "*.ini", "*_BackUpThisFolder_ButDontShipItWithYourGame", "PortableAppdata"))
    shutil.copy2(BUILD / "uzdoom" / "Release" / "uzdoom.exe", REVIEW / "uzdoom" / "uzdoom.exe")
    for pk3 in (BUILD / "uzdoom" / "Release").glob("*.pk3"):
        shutil.copy2(pk3, REVIEW / "uzdoom" / pk3.name)
    plugins = REVIEW / "dfu" / "DaggerfallUnity_Data" / "Plugins" / "x86_64"
    plugins.mkdir(parents=True, exist_ok=True)
    shutil.copy2(BUILD / "bridge" / "Release" / "doomerfall_bridge.dll", plugins / "doomerfall_bridge.dll")
    (REVIEW / "dfu" / "Portable.txt").write_text("")
    install.isolate_registry(REVIEW / "dfu")
    if not (REVIEW / "data").exists():
        shutil.copytree(SOURCE / "data", REVIEW / "data")
    shutil.copy2(BUILD / "launcher" / "Release" / "doomerfall-launcher.exe", REVIEW / "doomerfall-launcher.exe")
    for pk3 in ("dfitems.pk3", "doomerfall-drla.pk3"):
        shutil.copy2(SOURCE / pk3, REVIEW / pk3)
    subprocess.check_call([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(REVIEW / "doomerfall.pk3")])
    (REVIEW / "play" / "saves").mkdir(parents=True, exist_ok=True)
    shutil.copy2(SOURCE / "play" / "saves" / "save18.zds", REVIEW / "play" / "saves" / "save18.zds")
    print("assembled", REVIEW)


def run(name, town, passes, timeout):
    """town: None loads the Bugged save, otherwise the DDT map to start in."""
    runs = REVIEW / "run"
    saves = runs / "saves"
    saves.mkdir(parents=True, exist_ok=True)
    shutil.copy2(REVIEW / "play" / "saves" / "save18.zds", saves / "bugged.zds")  # a fresh copy each run
    uz_log, df_log, console, launcher = runs / f"{name}-uz.log", runs / f"{name}-df.log", runs / f"log-{name}.txt", runs / f"{name}-launcher.log"
    for path in (uz_log, df_log, console, launcher):
        path.unlink(missing_ok=True)
    data = REVIEW / "data"
    # -dfflow on both sides or neither: with it on Doom alone (town mode), Doom's flow hold never clears.
    uz = ["-noactivate"] + ([] if town else ["-dfflow"]) + ["-config", str(runs / f"{name}.ini"), "-savedir", str(saves), "-dfbridgelog", str(uz_log), "-nosound",
          "-ddtowncache", str(data / "cache"), "-ddconverter", str(data / "converter" / "DungeonConverter.exe"), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"),
          "+logfile", name, "+vid_fullscreen", "0", "+wipetype", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0"]
    uz += ["+map", town] if town else ["-loadgame", "bugged.zds"]
    df = ["-dfsynctest" if town else "-dfflow", str(GAME / "DAGGER"), "-dfbridgelog", str(df_log), "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "360",
          "-dfquestparsetest", str(passes)]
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
        time.sleep(0.5)
        if "questparsetest: done" in read(df_log):
            reason = "test finished"
            break
        if any(k in read(console) for k in FATAL):
            reason = "fatal"
            break
    if proc.poll() is None:
        subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc.wait()
    print("stopped:", reason)
    for line in read(df_log).splitlines():
        if "questparsetest:" in line:
            print(line[:600])


ap = argparse.ArgumentParser()
ap.add_argument("command", choices=("assemble", "run"))
ap.add_argument("name", nargs="?", default="p")
ap.add_argument("--town", action="store_true", help="a fresh session in Privateer's Hold's town instead of the Bugged save")
ap.add_argument("--map", help="start a fresh session in this generated town map, e.g. DDT09183 (the City of Daggerfall)")
ap.add_argument("--passes", type=int, default=2)
ap.add_argument("--timeout", type=int, default=150)
args = ap.parse_args()
if args.command == "assemble":
    assemble()
else:
    run(args.name, args.map or ("DDT07154" if args.town else None), args.passes, args.timeout)
