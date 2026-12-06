"""Monsters in doorways get shoved clear (goal 20261206-004929). See harness.zs for the cases.

usage: run_door_push.py paired | solo | check   [--root DIR] [--data SUBDIR] [--tag NAME] [--kinds A,B,C] [--ch] [--visible]
paired: both real games through the launcher, minimized: enters Privateer's Hold from its town and runs the cases with
        the DRLA set (the monsters are spawned by stock name, so DRLA's replacements come).
solo:   UZDoom alone on the converted Privateer's Hold (MAP01), no Daggerfall. --visible (paired) shows both windows, for watching. --ch adds Colourful Hell (DOOM2.WAD, CH, DRLA, ch-compat).
check:  DOOM.WAD E1M1 with the door runtime, stock and with the DRLA set: loads with no script errors.
--root is a folder made by scripts/play/install.py whose data/ddruntime.pk3 holds the door runtime to test
(tools/lockpick/patch_runtime_doors.py puts this checkout's door_objects.zs in it). Logs go to <root>/test.
Run the whole script inside quiet_run.py.
"""
import re
import struct
import subprocess
import sys
import time
import zipfile
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
ARGS = sys.argv[1:]


def opt(name, default):
    return ARGS[ARGS.index(name) + 1] if name in ARGS else default


ROOT = Path(opt("--root", r"D:\dev\DoomDaggerfall-loop\review\door-push"))
DATADIR = ROOT / opt("--data", "data")  # the converted data and caches
RUNTIME = Path(opt("--runtime", str(DATADIR / "ddruntime.pk3")))  # the door runtime to test (--runtime: another copy, such as an unpatched one)
MODE = ARGS[0] if ARGS else "paired"
TAG = opt("--tag", MODE)
KINDS = opt("--kinds", "DoomImp,BaronOfHell,Arachnotron,Cyberdemon").split(",")
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = [MODS / n for n in ("DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3")]
DATA = ["ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3"]
GROUP = 7154
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map")
RUNS = ROOT / "test"
RUNS.mkdir(parents=True, exist_ok=True)


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def town_door():
    """The town door into Privateer's Hold (as tools/lockpick/paired/run_paired.py)."""
    with open(DATADIR / "cache" / f"T{GROUP:05d}.ddt", "rb") as f:
        f.read(4)
        count = struct.unpack("<i", f.read(4))[0]
        heads = [(f.read(8).rstrip(b"\0").decode(), *struct.unpack("<II", f.read(8))) for _ in range(count)]
        lumps = {name: zlib.decompress(f.read(packed)) if raw else b"" for name, raw, packed in heads}
    return next(l.split() for l in lumps["DDDOORS"].decode().splitlines() if l.startswith("1 187853213"))[3:8]


def harness(door):
    text = (HERE / "harness.zs").read_text()
    text = text.replace("@DOOR@", ", ".join(door)).replace("@KINDS@", ", ".join(f'"{k}"' for k in KINDS))
    path = RUNS / f"harness-{TAG}.pk3"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("zscript.txt", text)
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "DPHarness" }\n')
    return path


def watch(proc, console, timeout, done="DPDONE"):
    reason, end = "timeout", time.time() + timeout
    while time.time() < end and proc.poll() is None:
        time.sleep(0.25)
        body = read(console)
        if done and done in body:
            reason = "harness finished"
            time.sleep(1)
            break
        if any(k in body for k in FATAL) or re.search(r"[1-9]\d* errors?(, \d+ warnings?)? while (compiling|parsing)", body):
            reason = "fatal"
            break
    if proc.poll() is None:
        subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc.wait()
    return reason


def uz_common(tag):
    return ["-noactivate", "-config", str(RUNS / f"{tag}.ini"), "-nosound", "-noautoload", "-skill", "3", "+logfile", tag,
            "+vid_fullscreen", "0", "+wipetype", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0"]


def report(console, reason):
    print(f"{TAG} stopped:", reason)
    for line in read(console).splitlines():
        if re.match(r"DP[A-Z]+ ", line) or "DFDOOR shove" in line or any(k in line for k in FATAL) or "error" in line.lower() and "zscript" in line.lower():
            print(" ", line[:260])


def paired():
    console = RUNS / f"log-{TAG}.txt"
    uz_log, df_log, launcher = RUNS / f"{TAG}-uz.log", RUNS / f"{TAG}-df.log", RUNS / f"{TAG}-launcher.log"
    for path in (console, uz_log, df_log, launcher):
        path.unlink(missing_ok=True)
    uz = uz_common(TAG) + ["-savedir", str(RUNS / "saves"), "-dfbridgelog", str(uz_log), "-ddtowncache", str(DATADIR / "cache"),
                           "-ddconverter", str(DATADIR / "converter" / "DungeonConverter.exe"), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"),
                           "+map", f"DDT{GROUP:05d}"]
    df = ["-dfbridgelog", str(df_log), "-dfsynctest", str(GAME / "DAGGER"), "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "360"]
    timeout = 240
    command = [str(ROOT / "doomerfall-launcher.exe"), *([] if "--visible" in ARGS else ["--minimized", "--nodraw"]), "--uzdoom", str(ROOT / "uzdoom" / "uzdoom.exe"),
               "--dfu", str(ROOT / "dfu" / "DaggerfallUnity.exe"), "--iwad", str(GAME / "wads" / "DOOM2.WAD"), "--uzdoom-cwd", str(RUNS), "--log", str(launcher)]
    for mod in DRLA + [RUNTIME if n == "ddruntime.pk3" else DATADIR / n for n in DATA] + [ROOT / "dfitems.pk3", ROOT / "doomerfall.pk3", ROOT / "doomerfall-drla.pk3", harness(town_door())]:
        command += ["--mod", str(mod)]
    for arg in uz:
        command += ["--uzdoom-arg", arg]
    for arg in df:
        command += ["--dfu-arg", arg]
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    report(console, watch(proc, console, timeout))


def solo_files():
    files = [RUNTIME if n == "ddruntime.pk3" else DATADIR / n for n in DATA if n != "overworld.pk3"] + [ROOT / "dfitems.pk3", ROOT / "doomerfall.pk3"]
    if "--ch" in ARGS:
        return [MODS / "ColourfulHell_1_04.pk3"] + DRLA + [opt("--chcompat", str(ROOT / "ch-compat.pk3"))] + files + [ROOT / "doomerfall-drla.pk3"]
    return DRLA + files + [ROOT / "doomerfall-drla.pk3"]


def solo():
    console = RUNS / f"log-{TAG}.txt"
    console.unlink(missing_ok=True)
    cmd = [str(ROOT / "uzdoom" / "uzdoom.exe"), "-iwad", str(GAME / "wads" / "DOOM2.WAD"), "-file", *map(str, solo_files()), str(harness(["0"] * 5)), *uz_common(TAG), "+map", "MAP01"]
    proc = subprocess.Popen(cmd, cwd=RUNS, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    report(console, watch(proc, console, 120))


def check():
    """DOOM.WAD E1M1 with the door runtime: stock, and with the DRLA set (as play_drlax.bat)."""
    for name, extra in (("check-stock", []), ("check-drla", DRLA)):
        console = RUNS / f"log-{name}.txt"
        console.unlink(missing_ok=True)
        cmd = [str(ROOT / "uzdoom" / "uzdoom.exe"), "-iwad", str(GAME / "wads" / "DOOM.WAD"), "-file", *map(str, extra), str(RUNTIME),
               str(ROOT / "doomerfall.pk3"), *uz_common(name), "+map", "E1M1"]
        proc = subprocess.Popen(cmd, cwd=RUNS, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        end = time.time() + 30
        while time.time() < end and proc.poll() is None and "Hangar" not in read(console) and not any(k in read(console) for k in FATAL):
            time.sleep(0.5)
        time.sleep(4)
        reason = watch(proc, console, 1, done=None)
        body = read(console)
        errors = [l for l in body.splitlines() if any(k in l for k in FATAL) or re.search(r"error", l, re.I) and "script" in l.lower()]
        print(f"{name}: map entered {'Hangar' in body or 'E1M1' in body}, {len(errors)} script/fatal errors")
        for l in errors[:5]:
            print("  ", l[:200])


{"paired": paired, "solo": solo, "check": check}[MODE]()
