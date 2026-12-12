"""Daggerfall's building locks in Doom: closed shops and locked houses stay shut (oversightfix 02).

usage: building_locks.py assemble | run MODE | wad
assemble: makes D:\\dev\\DoomDaggerfall-loop\\review\\building-locks from the shop-gunset-load review folder (data, mods,
          Doomerfall pk3s, the Daggerfall Unity portable settings) with this lane's builds: UZDoom, bridge DLL and
          launcher from D:\\dev\\DoomDaggerfall-build\\bdoors, Daggerfall Unity from this worktree. Writes play.bat.
run MODE: both real games on quiet_run's private desktop, with DRLA, in the test town, Daggerfall's clock set with the
          -dftownhour test flag. Presses Use at one town door:
          shop-night  a general store at 02:00: expects the door to stay shut.
          shop-day    the same store at 12:00: expects Doom to enter it.
          house-night a House1-4 building at 02:00: expects the door to stay shut.
wad:      DOOM.WAD E1M1 with no bridge, stock and with the DRLA set, with the Doomerfall mod loaded.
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
REPO = HERE.parents[1]
REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\building-locks")
SOURCE = Path(r"D:\dev\DoomDaggerfall-loop\review\shop-gunset-load")
BUILD = Path(r"D:\dev\DoomDaggerfall-build\bdoors")
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
ARENA2 = GAME / "DAGGER" / "ARENA2"
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
DATA = ["ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3"]
GROUP = 7154
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map")
MODES = {"shop-night": ("shop", 2), "shop-day": ("shop", 12), "house-night": ("house", 2)}
WANT = {"shop": lambda k: k == "GeneralStore", "house": lambda k: re.fullmatch(r"House[1-4]", k) is not None}


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def lumps(path):
    with open(path, "rb") as f:
        f.read(4)
        count = struct.unpack("<i", f.read(4))[0]
        heads = [(f.read(8).rstrip(b"\0").decode(), *struct.unpack("<II", f.read(8))) for _ in range(count)]
        return {name: zlib.decompress(f.read(packed)) if raw else b"" for name, raw, packed in heads}


def buildings():
    out = subprocess.run(["dotnet", str(REVIEW / "data" / "converter" / "DungeonConverter.dll"), "--group", str(GROUP), "--list-buildings", "--arena2", str(ARENA2)],
                         stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace").stdout
    return {int(m[0]): m[1] for m in re.findall(r"BUILDING (\d+) (\S+)", out)}


def door_row(kind):
    rows = [l.split() for l in lumps(REVIEW / "data" / "cache" / f"T{GROUP:05d}.ddt")["DDDOORS"].decode().splitlines()]
    types = buildings()
    row = next(r for r in rows if r[0] == "0" and WANT[kind](types.get(int(r[1]), "")))
    return row, types[int(row[1])]


def assemble():
    REVIEW.mkdir(parents=True, exist_ok=True)
    for name in ("uzdoom", "dfu", "data"):
        shutil.rmtree(REVIEW / name, ignore_errors=True)
    (REVIEW / "uzdoom").mkdir()
    release = BUILD / "uzdoom" / "Release"
    for item in (SOURCE / "uzdoom").iterdir():
        src = release / item.name
        if src.is_dir():
            shutil.copytree(src, REVIEW / "uzdoom" / item.name)
        elif src.exists():
            shutil.copy2(src, REVIEW / "uzdoom" / item.name)
        elif item.is_file() and item.suffix == ".dll":
            shutil.copy2(item, REVIEW / "uzdoom" / item.name)  # sound libraries the build does not produce
        else:
            raise SystemExit(f"missing from the UZDoom build: {src}")
    shutil.copytree(REPO / "daggerfall-unity-master" / "Builds" / "Windows64", REVIEW / "dfu", ignore=shutil.ignore_patterns("Player*.log", "*.pdb"))
    shutil.copy2(BUILD / "bridge" / "Release" / "doomerfall_bridge.dll", REVIEW / "dfu" / "DaggerfallUnity_Data" / "Plugins" / "x86_64" / "doomerfall_bridge.dll")
    shutil.copy2(SOURCE / "dfu" / "Portable.txt", REVIEW / "dfu" / "Portable.txt")
    (REVIEW / "dfu" / "PortableAppdata").mkdir()
    for name in ("settings.ini", "KeyBinds.txt"):
        shutil.copy2(SOURCE / "dfu" / "PortableAppdata" / name, REVIEW / "dfu" / "PortableAppdata" / name)
    shutil.copy2(BUILD / "launcher" / "Release" / "doomerfall-launcher.exe", REVIEW / "doomerfall-launcher.exe")
    for name in ("dfitems.pk3", "doomerfall.pk3", "doomerfall-drla.pk3"):
        shutil.copy2(SOURCE / name, REVIEW / name)
    shutil.copytree(SOURCE / "data", REVIEW / "data", ignore=shutil.ignore_patterns("S*.ddt", "S*.wad"))
    write_demo()
    print("assembled", REVIEW)


def launch_line(extra_pk3, hour):
    mods = " ".join(f'--mod "{MODS / n}"' for n in DRLA)
    data = " ".join(f'--mod "%HERE%data\\{n}"' for n in DATA)
    dagger = GAME / "DAGGER"
    return (f"start \"\" \"%HERE%doomerfall-launcher.exe\" --nodraw --uzdoom \"%HERE%uzdoom\\uzdoom.exe\" --dfu \"%HERE%dfu\\DaggerfallUnity.exe\" --iwad \"{GAME / 'wads' / 'DOOM2.WAD'}\" {mods} {data} "
            f"--mod \"%HERE%dfitems.pk3\" --mod \"%HERE%doomerfall.pk3\" --mod \"%HERE%doomerfall-drla.pk3\" --mod \"%HERE%{extra_pk3}\" --uzdoom-cwd \"%HERE%play\" --log \"%HERE%play\\launcher.log\" "
            "--uzdoom-arg -config --uzdoom-arg \"%HERE%play\\uzdoom.ini\" --uzdoom-arg -savedir --uzdoom-arg \"%HERE%play\\saves\" --uzdoom-arg -dfbridgelog --uzdoom-arg \"%HERE%play\\uz.log\" "
            "--uzdoom-arg -ddtowncache --uzdoom-arg \"%HERE%data\\cache\" --uzdoom-arg -ddconverter --uzdoom-arg \"%HERE%data\\converter\\DungeonConverter.exe\" "
            f"--uzdoom-arg -ddarena2 --uzdoom-arg \"{dagger}\\ARENA2\" --uzdoom-arg -skill --uzdoom-arg 3 --uzdoom-arg +map --uzdoom-arg DDT{GROUP:05d} --uzdoom-arg +vid_fullscreen --uzdoom-arg 0 --uzdoom-arg +i_pauseinbackground --uzdoom-arg 0 "
            f"--dfu-arg -dfbridgelog --dfu-arg \"%HERE%play\\df.log\" --dfu-arg -dfsynctest --dfu-arg \"{dagger}\" --dfu-arg -dftownhour --dfu-arg {hour} --dfu-arg -screen-fullscreen --dfu-arg 0 --dfu-arg -screen-width --dfu-arg 1280 --dfu-arg -screen-height --dfu-arg 800 %BINDS%\r\n")


def write_demo():
    door, kind = door_row("shop")
    start = f"""version "4.14"
// Demo only: starts the player a few steps from a general store door, facing it.
class BLDemoStart : StaticEventHandler
{{
	bool done;
	override void WorldLoaded(WorldEvent e) {{ if (e.IsSaveGame) done = true; }}
	override void WorldTick()
	{{
		if (done || level.maptime < 5 || !players[0].mo) return;
		done = true;
		let p = players[0].mo;
		p.SetOrigin(({door[3]} + {door[6]} * 160, {door[4]} + {door[7]} * 160, {door[5]}), false);
		p.angle = atan2(-({door[7]}), -({door[6]}));
	}}
}}
"""
    with zipfile.ZipFile(REVIEW / "demo_start.pk3", "w") as z:
        z.writestr("zscript.txt", start)
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "BLDemoStart" }\n')
    head = ("set \"HERE=%~dp0\"\r\n"
            "if not exist \"%HERE%play\" mkdir \"%HERE%play\"\r\n"
            "set BINDS=\r\n"
            "if not exist \"%HERE%play\\uzdoom.ini\" set BINDS=--uzdoom-arg +bind --uzdoom-arg q --uzdoom-arg \"netevent df_info\" "
            "--uzdoom-arg +bind --uzdoom-arg i --uzdoom-arg \"netevent df_inventory\" --uzdoom-arg +bind --uzdoom-arg k --uzdoom-arg \"netevent df_fast_travel\"\r\n")
    (REVIEW / "play.bat").write_text(
        "@echo off\r\nrem Building locks (oversightfix 02). Night (02:00, set by the -dftownhour test flag), in town facing a general store.\r\n"
        "rem Press Use (E) on the door: it stays shut and Daggerfall says \"Locked.\" Houses are locked at night too.\r\n"
        "rem play-day.bat starts the same place at noon: the store lets you in.\r\n" + head + launch_line("demo_start.pk3", 2), newline="")
    (REVIEW / "play-day.bat").write_text(
        "@echo off\r\nrem Building locks: the same general store at noon (12:00). Press Use (E) on the door: you walk in.\r\n" + head + launch_line("demo_start.pk3", 12), newline="")


def run(mode):
    kind, hour = MODES[mode]
    runs = REVIEW / "run" / mode
    shutil.rmtree(runs, ignore_errors=True)
    (runs / "saves").mkdir(parents=True)
    door, btype = door_row(kind)
    print("door", " ".join(door[:3]), btype, "hour", hour)
    harness = runs / "harness.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.writestr("zscript.txt", (HERE / "harness.zs").read_text().replace("@DOOR@", ", ".join(door[3:8])))
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "BLHarness" }\n')
    console, uz_log, df_log = runs / "log-console.txt", runs / "uz.log", runs / "df.log"
    uz = ["-config", str(runs / "uzdoom.ini"), "-savedir", str(runs / "saves"), "-dfbridgelog", str(uz_log), "-noautoload", "-skill", "3",
          "-ddtowncache", str(REVIEW / "data" / "cache"), "-ddconverter", str(REVIEW / "data" / "converter" / "DungeonConverter.exe"), "-ddarena2", str(ARENA2),
          "+logfile", "console", "+wipetype", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0",
          "+vid_fullscreen", "0", "+map", f"DDT{GROUP:05d}"]
    df = ["-dfbridgelog", str(df_log), "-dfsynctest", str(GAME / "DAGGER"), "-dftownhour", str(hour), "-screen-fullscreen", "0", "-screen-width", "1280", "-screen-height", "800"]
    timeout = 150
    command = [sys.executable, QUIET, "--timeout", str(timeout), "--", str(REVIEW / "doomerfall-launcher.exe"), "--nodraw",
               "--uzdoom", str(REVIEW / "uzdoom" / "uzdoom.exe"), "--dfu", str(REVIEW / "dfu" / "DaggerfallUnity.exe"), "--iwad", str(GAME / "wads" / "DOOM2.WAD"),
               "--uzdoom-cwd", str(runs), "--log", str(runs / "launcher.log")]
    for mod in [MODS / n for n in DRLA] + [REVIEW / "data" / n for n in DATA] + [REVIEW / "dfitems.pk3", REVIEW / "doomerfall.pk3", REVIEW / "doomerfall-drla.pk3", harness]:
        command += ["--mod", str(mod)]
    for arg in uz:
        command += ["--uzdoom-arg", arg]
    for arg in df:
        command += ["--dfu-arg", arg]
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    reason, end = "timeout", time.time() + timeout + 3
    while time.time() < end and proc.poll() is None:
        time.sleep(0.2)
        body = read(console)
        if any(k in body for k in FATAL):
            reason = "fatal"
            break
        m = re.search(r"BLDONE (.*)", body)
        if m:
            reason = m[1]
            time.sleep(1)
            break
    subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    proc.wait()
    print("result:", reason)
    for line in read(console).splitlines():
        if line.startswith("BL") or "Script error" in line or any(k in line for k in FATAL):
            print("doom:", line[:240])
    for line in read(df_log).splitlines():
        if re.search(r"doors: |town: test clock|transition \d+:", line):
            print("df:", line[:300])
    for line in read(uz_log).splitlines():
        if re.search(r"doors: building|transition \d+:", line):
            print("uz:", line[:240])
    return reason


def wad():
    runs = REVIEW / "run" / "wad"
    runs.mkdir(parents=True, exist_ok=True)
    for label, mods in (("stock", []), ("drla", [str(MODS / n) for n in DRLA])):
        log, ini = runs / f"log-wad-{label}.txt", runs / f"wad-{label}.ini"
        log.unlink(missing_ok=True)
        ini.unlink(missing_ok=True)
        command = [sys.executable, QUIET, "--timeout", "30", "--cwd", str(runs), "--", str(REVIEW / "uzdoom" / "uzdoom.exe"), "-iwad", str(GAME / "wads" / "DOOM.WAD"),
                   "-config", str(ini), "-noautoload", "-skill", "3", "-file", *mods, str(REVIEW / "doomerfall.pk3"), "+logfile", f"wad-{label}",
                   "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+vid_fullscreen", "0", "+map", "E1M1", "+wait 140;quit"]
        code = subprocess.call(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        lines = read(log).splitlines()
        print(label, "exit", code, "| E1M1 entered", any("E1M1" in l for l in lines), "| script errors", sum("Script error" in l for l in lines),
              "| fatal", sum(any(k in l for k in FATAL) for l in lines))


ap = argparse.ArgumentParser()
ap.add_argument("command", choices=("assemble", "run", "wad"))
ap.add_argument("mode", nargs="?", default="shop-night", choices=tuple(MODES))
args = ap.parse_args()
if args.command == "assemble":
    assemble()
elif args.command == "run":
    run(args.mode)
else:
    wad()
