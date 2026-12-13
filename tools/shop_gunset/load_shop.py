"""Shops stock guns after loading a Doomerfall save in a fresh session (oversightfix, 2026-12-12).

usage: load_shop.py assemble | save | run NAME [--old] | check

assemble  builds REVIEW from the questleaders review folder (Daggerfall Unity and bridge of 2026-12-09, launcher, data,
          its UZDoom kept as uzdoom-old for the control run), this lane's UZDoom build (BUILD), this checkout's
          doomerfall.pk3, and the city 9183 town cache from review/arrival-pause; writes play.bat.
save      session A: a fresh session (+map DDT09183, no New Game) walks into the city's weaponsmith (enter.zs); entering
          autosaves; no shelf is opened. The autosave is kept as REVIEW/weaponsmith.zds.
run       session B: a fresh -dfflow session that only loads weaponsmith.zds (-loadgame, no New Game) and presses Use on
          the shelves and the shopkeeper (tools/shop_menu/harness.zs). Daggerfall's -dfshoptest logs the first shelf's
          Doom guns; the shop ledger logs every shelf it stocks. --old uses uzdoom-old and its doomerfall.pk3 (the control).
check     E1M1 of DOOM.WAD with no bridge, stock and with DRLA, on this lane's UZDoom.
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
sys.path.insert(0, str(REPO / "scripts" / "play"))
argv, sys.argv = sys.argv, sys.argv[:1]
import install  # noqa: E402  (only for its registry isolation)
sys.argv = argv

REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\shop-gunset-load")
SOURCE = Path(r"D:\dev\DoomDaggerfall-loop\review\questleaders")
CITY_CACHE = Path(r"D:\dev\DoomDaggerfall-loop\review\arrival-pause\data\cache")
BUILD = Path(r"D:\dev\DoomDaggerfall-build\uzdoom-gunset\Release")
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
DATA = ("ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3")
GROUP = 9183  # a city with a weaponsmith
# A Doom actor class in a shown name: DRLA's RL prefix, or a class name ending in Pickup or Item.
INTERNAL = re.compile(r"\bRL[A-Z0-9]\w*|\b\w+(?:Pickup|Item)\b")
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map", "_harness.pk3:zscript.txt, line")


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def assemble():
    REVIEW.mkdir(parents=True, exist_ok=True)
    for name, source in (("dfu", SOURCE / "dfu"), ("uzdoom-old", SOURCE / "uzdoom"), ("data", SOURCE / "data")):
        if not (REVIEW / name).exists():
            shutil.copytree(source, REVIEW / name, ignore=shutil.ignore_patterns("*.ini", "PortableAppdata"))
    if (REVIEW / "uzdoom").exists():
        shutil.rmtree(REVIEW / "uzdoom")
    shutil.copytree(BUILD, REVIEW / "uzdoom", ignore=shutil.ignore_patterns("*.pdb", "*.ini"))
    for extra in ("sndfile.dll", "soft_oal.dll", "fm_banks", "soundfonts"):
        source = SOURCE / "uzdoom" / extra
        if source.is_dir():
            shutil.copytree(source, REVIEW / "uzdoom" / extra, dirs_exist_ok=True)
        elif source.exists() and not (REVIEW / "uzdoom" / extra).exists():
            shutil.copy2(source, REVIEW / "uzdoom" / extra)
    (REVIEW / "dfu" / "Portable.txt").write_text("")
    install.isolate_registry(REVIEW / "dfu")
    shutil.copy2(CITY_CACHE / f"T{GROUP:05d}.ddt", REVIEW / "data" / "cache" / f"T{GROUP:05d}.ddt")
    for name in ("doomerfall-launcher.exe", "dfitems.pk3", "doomerfall-drla.pk3"):
        shutil.copy2(SOURCE / name, REVIEW / name)
    shutil.copy2(SOURCE / "doomerfall.pk3", REVIEW / "doomerfall-old.pk3")
    subprocess.check_call([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(REVIEW / "doomerfall.pk3")])
    write_demo()
    print("assembled", REVIEW)


def lumps(path):
    with open(path, "rb") as f:
        f.read(4)
        count = struct.unpack("<i", f.read(4))[0]
        heads = [(f.read(8).rstrip(b"\0").decode(), *struct.unpack("<II", f.read(8))) for _ in range(count)]
        return {name: zlib.decompress(f.read(packed)) if raw else b"" for name, raw, packed in heads}


def building_door(kind):
    """The first door of a building of this Daggerfall type in the town (as tools/weapon_values/sale_test.py does it)."""
    listed = subprocess.run([str(REVIEW / "data" / "converter" / "DungeonConverter.exe"), "--group", str(GROUP), "--list-buildings", "--arena2", str(GAME / "DAGGER" / "ARENA2")],
                            stdin=subprocess.DEVNULL, capture_output=True, text=True)
    types = {int(m[0]): m[1] for m in re.findall(r"BUILDING (\d+) (\S+)", listed.stdout)}
    rows = [l.split() for l in lumps(REVIEW / "data" / "cache" / f"T{GROUP:05d}.ddt")["DDDOORS"].decode().splitlines() if l.startswith("0 ")]
    found = next((r for r in rows if types.get(int(r[1])) == kind), None)
    if not found:
        raise SystemExit(f"no {kind} in town {GROUP}")
    return found


def mods(old=False):
    return [MODS / n for n in DRLA] + [REVIEW / "data" / n for n in DATA] + [REVIEW / n for n in ("dfitems.pk3", "doomerfall-old.pk3" if old else "doomerfall.pk3", "doomerfall-drla.pk3")]


def launch(name, harness, uz_extra, df_extra, flow, timeout, done, old=False, start=None):
    runs = REVIEW / "run"
    saves = runs / f"{name}-saves"
    if saves.exists():
        shutil.rmtree(saves)
    saves.mkdir(parents=True)
    if start:  # a copy, since this run's own autosaves could overwrite the file it loads
        shutil.copy2(start, saves / "start.zds")
        uz_extra = uz_extra + ["-loadgame", "start.zds"]
    uz_log, df_log, console, launcher = runs / f"{name}-uz.log", runs / f"{name}-df.log", runs / f"log-{name}.txt", runs / f"{name}-launcher.log"
    for path in (uz_log, df_log, console, launcher):
        path.unlink(missing_ok=True)
    data = REVIEW / "data"
    uz = ["-noactivate"] + (["-dfflow"] if flow else []) + ["-config", str(runs / f"{name}.ini"), "-savedir", str(saves), "-dfbridgelog", str(uz_log), "-nosound",
          "-ddtowncache", str(data / "cache"), "-ddconverter", str(data / "converter" / "DungeonConverter.exe"), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"),
          "-skill", "3", "+logfile", name, "+vid_fullscreen", "0", "+wipetype", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
          "+vid_lowerinbackground", "0", "-file", str(harness)] + uz_extra
    # -dfflow on both sides or neither (tools/quest_foes/quest_foes.py).
    df = ["-dfflow" if flow else "-dfsynctest", str(GAME / "DAGGER"), "-dfbridgelog", str(df_log), "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "360"] + df_extra
    command = [sys.executable, QUIET, "--timeout", str(timeout), "--", str(REVIEW / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
               "--uzdoom", str(REVIEW / ("uzdoom-old" if old else "uzdoom") / "uzdoom.exe"), "--dfu", str(REVIEW / "dfu" / "DaggerfallUnity.exe"),
               "--iwad", str(GAME / "wads" / "DOOM2.WAD"), "--uzdoom-cwd", str(runs), "--log", str(launcher)]
    for mod in mods(old):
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
        if done in body:
            reason = "route finished"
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
        if re.match(r"(SG|ND)[A-Z]+ ", line) or any(k in line for k in FATAL):
            print(line[:190])
    return saves, uz_log, df_log


def harness_pk3(name, source, cls, door):
    path = REVIEW / "run" / f"{name}_harness.pk3"
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("zscript.txt", source.read_text().replace("@DOOR@", ", ".join(door[3:8])))
        z.writestr("mapinfo.txt", f'gameinfo {{ addeventhandlers = "{cls}" }}\n')
    return path


def save(old=False):
    door = building_door("WeaponSmith")
    print("weaponsmith door", door[:3], "building", door[1])
    name = "save-old" if old else "save"
    harness = harness_pk3(name, HERE / "enter.zs", "SGEnter", door)
    saves, uz_log, df_log = launch(name, harness, ["+map", f"DDT{GROUP:05d}"], [], False, 480, "SGDONE", old)  # the interior may be converted on first entry
    for line in read(uz_log).splitlines():
        if re.search(r"save( \d+)?: (autosave|written|committed|done)", line):
            print("uz", line[:200])
    autos = sorted(saves.glob("auto*.zds"), key=lambda p: p.stat().st_mtime)
    if not autos:
        raise SystemExit("no autosave was written")
    kept = REVIEW / ("weaponsmith-old.zds" if old else "weaponsmith.zds")
    shutil.copy2(autos[-1], kept)
    print("kept", autos[-1].name, "as", kept)


def run(name, old, shelf=None, start="weaponsmith.zds"):
    door = building_door("WeaponSmith")
    harness = harness_pk3(name, REPO / "tools" / "shop_menu" / "harness.zs", "SMHarness", door)
    if shelf is not None:  # open only the container at this index (nearest first): -dfshoptest logs the Doom guns of the first Buy window
        text = zipfile.ZipFile(harness).read("zscript.txt").decode()
        text = text.replace("const MAXBOXES = 6;", f"const MAXBOXES = {shelf + 1};").replace('Console.Printf("NDLIST', f'boxIndex = {shelf}; Console.Printf("NDLIST')
        with zipfile.ZipFile(harness, "w") as z:
            z.writestr("zscript.txt", text)
            z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "SMHarness" }\n')
    _, uz_log, df_log = launch(name, harness, [], ["-dfshoptest"], True, 240, "NDDONE", old, REVIEW / start)
    for line in read(uz_log).splitlines():
        if re.search(r"load \d+:|plain load|new game:|doomitems: starter", line):
            print("uz", line[:200])
    guns, internal = 0, []
    for line in read(df_log).splitlines():
        if re.search(r"shop ledger: shelf|shoptest: (shelf Doom gun|shop type|Buy)|starter gun|error|FAILED", line):
            print("df", line[:400])
        guns += "shelf Doom gun" in line
        # bugfix 30: a shown name must be the gun's real name, never its Doom class ("Mithril RLChaingunPickup").
        named = re.findall(r'shelf Doom gun "([^"]*)"', line)
        shown = re.search(r"Buy window: nothing to trade among \d+ shown: (.*)", line)
        if shown:
            named += re.split(r" \(value \d+(?:, equipped)?\)(?:, )?", shown.group(1))
        internal += [n for n in named if INTERNAL.search(n)]
    print(f"RESULT {name}: {guns} Doom guns on the first weaponsmith shelf opened" + ("" if shelf is None else f" (container {shelf})"))
    if internal:
        print(f"FAIL {name}: {len(internal)} names show an internal class name: " + ", ".join(sorted(set(internal))))
        sys.exit(1)
    if guns:
        print(f"PASS {name}: every Doom gun name on the shelf is a real name")


def write_demo():
    dagger = GAME / "DAGGER"
    modargs = " ".join(f'--mod "{m}"' for m in mods()).replace(str(REVIEW) + "\\", "%HERE%")
    (REVIEW / "play.bat").write_text(
        "@echo off\r\n"
        "rem Shops sell guns after loading a Doomerfall save in a fresh session (oversightfix 2026-12-12).\r\n"
        "rem Both games start fresh and load the save \"weaponsmith\" (no New Game): you are inside a city weaponsmith whose shelves\r\n"
        "rem have never been opened. Open its shelves (E): Doom guns are on sale, as after a New Game.\r\n"
        "rem Before the fix, a session that only loaded a save had no Doom guns in any shop.\r\n"
        "set \"HERE=%~dp0\"\r\n"
        "if not exist \"%HERE%play\\saves\" mkdir \"%HERE%play\\saves\"\r\n"
        "copy /y \"%HERE%weaponsmith.zds\" \"%HERE%play\\saves\\weaponsmith.zds\" >nul\r\n"
        "set BINDS=\r\n"
        "if not exist \"%HERE%play\\uzdoom.ini\" set BINDS=--uzdoom-arg +bind --uzdoom-arg q --uzdoom-arg \"netevent df_info\" --uzdoom-arg +bind --uzdoom-arg e --uzdoom-arg \"netevent df_interact\" "
        "--uzdoom-arg +bind --uzdoom-arg i --uzdoom-arg \"netevent df_inventory\"\r\n"
        f"start \"\" \"%HERE%doomerfall-launcher.exe\" --nodraw --uzdoom \"%HERE%uzdoom\\uzdoom.exe\" --dfu \"%HERE%dfu\\DaggerfallUnity.exe\" --iwad \"{GAME / 'wads' / 'DOOM2.WAD'}\" {modargs} "
        "--uzdoom-cwd \"%HERE%play\" --log \"%HERE%play\\launcher.log\" "
        "--uzdoom-arg -dfflow --uzdoom-arg -config --uzdoom-arg \"%HERE%play\\uzdoom.ini\" --uzdoom-arg -savedir --uzdoom-arg \"%HERE%play\\saves\" --uzdoom-arg -dfbridgelog --uzdoom-arg \"%HERE%play\\uz.log\" "
        "--uzdoom-arg -ddtowncache --uzdoom-arg \"%HERE%data\\cache\" --uzdoom-arg -ddconverter --uzdoom-arg \"%HERE%data\\converter\\DungeonConverter.exe\" "
        f"--uzdoom-arg -ddarena2 --uzdoom-arg \"{dagger}\\ARENA2\" --uzdoom-arg -skill --uzdoom-arg 3 --uzdoom-arg -loadgame --uzdoom-arg weaponsmith.zds --uzdoom-arg +vid_fullscreen --uzdoom-arg 0 --uzdoom-arg +i_pauseinbackground --uzdoom-arg 0 "
        f"--dfu-arg -dfflow --dfu-arg \"{dagger}\" --dfu-arg -dfbridgelog --dfu-arg \"%HERE%play\\df.log\" --dfu-arg -screen-fullscreen --dfu-arg 0 --dfu-arg -screen-width --dfu-arg 1280 --dfu-arg -screen-height --dfu-arg 800 %BINDS%\r\n",
        newline="")


def check():
    runs = REVIEW / "run"
    runs.mkdir(parents=True, exist_ok=True)
    for label, extra in (("stock", []), ("drla", [str(MODS / n) for n in DRLA])):
        log = runs / f"log-check-{label}.txt"
        log.unlink(missing_ok=True)
        command = [sys.executable, QUIET, "--timeout", "30", "--cwd", str(runs), "--", str(REVIEW / "uzdoom" / "uzdoom.exe"), "-noactivate", "-iwad", str(GAME / "wads" / "DOOM.WAD"),
                   "-config", str(runs / f"check-{label}.ini"), "-nosound", "-noautoload", "-skill", "3", "-file", *extra, "+logfile", f"check-{label}",
                   "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+vid_fullscreen", "0", "+map", "E1M1", "+wait 140;quit"]
        code = subprocess.call(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        body = read(log)
        print(label, "exit", code, "| script errors", sum("Script error" in l for l in body.splitlines()), "| fatal", any(k in body for k in FATAL),
              "| E1M1 entered", "E1M1" in body)


ap = argparse.ArgumentParser()
ap.add_argument("command", choices=("assemble", "save", "run", "check"))
ap.add_argument("name", nargs="?", default="b")
ap.add_argument("--old", action="store_true", help="run/save: uzdoom-old and its doomerfall.pk3 (the control)")
ap.add_argument("--shelf", type=int, help="run: open only the container at this index, nearest first")
ap.add_argument("--save", default="weaponsmith.zds", help="run: the save in REVIEW to load")
ap.add_argument("--review", type=Path, help="run/check: an assembled kit folder to use instead of REVIEW")
args = ap.parse_args()
if args.review:
    REVIEW = args.review
{"assemble": assemble, "save": lambda: save(args.old), "check": check}.get(args.command, lambda: run(args.name, args.old, args.shelf, args.save))()
