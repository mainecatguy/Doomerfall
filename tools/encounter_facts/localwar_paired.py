"""Paired run for local war rooms: a real Daggerfall dungeon whose plan holds a local war room, with both games.

usage: localwar_paired.py assemble | run GROUP [GROUP ...] [--stock] | candidates [N] | demo GROUP NOTE | check

assemble builds the review folder review\\localwar-paired from this checkout, in this lane's own folders: the bridge,
launcher and converter under D:\\dev\\DoomDaggerfall-build\\localwar-*, UZDoom from this lane's build tree
(uzdoom-quiet), this checkout's Daggerfall Unity build, and every data file from this checkout's converter
(scripts/play/install.py make_data). The portable Daggerfall settings come from review\\rest-enemies.
run tries each location GROUP (ddruntime.groups.tsv) in turn: it starts at the town's dungeon door (+map DDT<group>,
Daggerfall follows with -dfsynctest), enters, and runs localwar_harness.zs. It stops at the first dungeon whose plan
holds a local war room with both halves, after the harness has opened its door and watched it. DRLA is loaded as in the
play build unless --stock.
candidates prints dungeon location groups to try.
"""
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "scripts" / "play"))
sys.path.insert(0, str(REPO / "tools" / "runtime_dungeons"))
import install  # noqa: E402
from run_entries import ddt_lumps, convert, DUNGEON_GROUP  # noqa: E402

REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\localwar-paired")
BUILD = Path(r"D:\dev\DoomDaggerfall-build")
LANE_UZ = BUILD / "uzdoom-quiet" / "Release"
KIT = Path(r"D:\dev\DoomDaggerfall-loop\review\rest-enemies")  # only its portable Daggerfall settings
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
DATA_MODS = ("ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3")
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map", "errors while parsing")


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def assemble():
    REVIEW.mkdir(parents=True, exist_ok=True)
    bridge = install.build("bridge", BUILD / "localwar-bridge", "doomerfall_bridge")
    launcher = install.build("launcher", BUILD / "localwar-launcher", "doomerfall-launcher")
    print("built bridge and launcher")
    uz = install.replace_tree(LANE_UZ, REVIEW / "uzdoom")
    for dll in ("sndfile.dll", "soft_oal.dll"):
        shutil.copy2(install.SOUND_DLLS / dll, uz / dll)
    dfu = install.replace_tree(REPO / "daggerfall-unity-master" / "Builds" / "Windows64", REVIEW / "dfu")
    plugins = dfu / "DaggerfallUnity_Data" / "Plugins" / "x86_64"
    plugins.mkdir(parents=True, exist_ok=True)
    shutil.copy2(bridge / "doomerfall_bridge.dll", plugins / "doomerfall_bridge.dll")
    (dfu / "Portable.txt").write_text("")
    install.isolate_registry(dfu)
    shutil.copytree(KIT / "dfu" / "PortableAppdata", dfu / "PortableAppdata", dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("Player*.log", "Saves"))
    print("copied uzdoom and Daggerfall Unity")
    install.make_data(BUILD / "localwar-paired", REVIEW)
    print("made data")
    build = REPO / "scripts" / "doomerfall" / "build_pk3.py"
    subprocess.check_call([sys.executable, str(build), str(REVIEW / "doomerfall.pk3")], stdout=subprocess.DEVNULL)
    subprocess.check_call([sys.executable, str(build), "--drla", str(REVIEW / "doomerfall-drla.pk3")], stdout=subprocess.DEVNULL)
    shutil.copy2(launcher / "doomerfall-launcher.exe", REVIEW / "doomerfall-launcher.exe")
    print("assembled", REVIEW)


def candidates(n):
    rows = [l.split("\t") for l in read(REVIEW / "data" / "ddruntime.groups.tsv").splitlines()]
    picked = [r for r in rows if len(r) >= 4 and r[2] == "1" and " Dungeon" in r[3] and ";" not in r[3]]
    step = max(1, len(picked) // n)
    for r in picked[::step][:n]:
        print(r[0], r[3])


def run_group(group, stock):
    data, cache = REVIEW / "data", REVIEW / "data" / "cache"
    out = REVIEW / "run" / f"g{group}"
    shutil.rmtree(out, ignore_errors=True)
    (out / "saves").mkdir(parents=True)
    converter = data / "converter" / "DungeonConverter.exe"
    # The test character's date is in winter, so the game reads the town's winter file (as tools/runtime_dungeons).
    town = cache / f"T{group:05d}W.ddt"
    if not town.exists():
        convert(converter, group, town, BUILD / "localwar-paired" / "work" / f"T{group}", winter=True)
    doors = [l.split() for l in ddt_lumps(town)["DDDOORS"].decode().splitlines() if l.strip()]
    dungeon_doors = [d for d in doors if d[0] == "1"]
    if not dungeon_doors:
        print(f"group {group}: no dungeon door")
        return None
    door = min(dungeon_doors, key=lambda d: float(d[5]))
    map_id = int(door[1])
    print(f"group {group}: dungeon map {map_id} (group {DUNGEON_GROUP + (map_id & 0xFFFFF)}, converted on the door press)")
    with zipfile.ZipFile(out / "harness.pk3", "w") as z:
        z.writestr("zscript.txt", (HERE / "localwar_harness.zs").read_text().replace("@DOOR@", ", ".join(door[3:8])))
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "LWHarness" }\n')
    console = out / "log-console.txt"
    uz = ["-config", str(out / "uz.ini"), "-savedir", str(out / "saves"), "-dfbridgelog", str(out / "uz.log"), "-ddtowncache", str(cache),
          "-ddconverter", str(converter), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"), "-noautoload", "-skill", "3",
          "+logfile", "console", "+vid_fullscreen", "0", "+wipetype", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
          "+vid_lowerinbackground", "0", "+dd_debugmessages", "0", "+map", f"DDT{group:05d}"]
    df = ["-dfbridgelog", str(out / "df.log"), "-dfsynctest", str(GAME / "DAGGER"), "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "360"]
    timeout = 170
    command = [sys.executable, QUIET, "--timeout", str(timeout), "--", str(REVIEW / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
               "--uzdoom", str(REVIEW / "uzdoom" / "uzdoom.exe"), "--dfu", str(REVIEW / "dfu" / "DaggerfallUnity.exe"), "--iwad", str(GAME / "wads" / "DOOM2.WAD"),
               "--uzdoom-cwd", str(out), "--log", str(out / "launcher.log")]
    mods = ([] if stock else [MODS / n for n in DRLA]) + [data / n for n in DATA_MODS] + [REVIEW / "dfitems.pk3", REVIEW / "doomerfall.pk3"]
    mods += ([] if stock else [REVIEW / "doomerfall-drla.pk3"]) + [out / "harness.pk3"]
    for mod in mods:
        command += ["--mod", str(mod)]
    for a in uz:
        command += ["--uzdoom-arg", a]
    for a in df:
        command += ["--dfu-arg", a]
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    reason, end = "timeout", time.time() + timeout + 3
    while time.time() < end and proc.poll() is None:
        time.sleep(0.25)
        body = read(console)
        if any(k in body for k in FATAL) or 'Script error, "harness' in body:
            reason = "fatal"
            break
        if "LWDONE" in body:
            reason = "finished"
            time.sleep(1)
            break
    if proc.poll() is None:
        subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc.wait()
    body = read(console)
    print("  stopped:", reason)
    for line in body.splitlines():
        if line.startswith(("LW", "DDENC facts", "DDENC plan", "DDWAR")) or any(k in line for k in FATAL):
            print("  ", line[:260])
    for line in read(out / "df.log").splitlines():
        if "encounters: facts" in line or "Daggerfall is in dungeon" in line or "exception" in line.lower():
            print("   df", line[:220])
    done = next((l.split()[1] for l in body.splitlines() if l.startswith("LWDONE")), None)
    return done


def demo(group, note):
    """play.bat: the play build's launch, starting at this group's dungeon door in a window, with no test harness."""
    q = lambda a: f'"{a}"' if " " in str(a) or "\\" in str(a) else str(a)
    here = str(REVIEW) + "\\"
    command = [REVIEW / "doomerfall-launcher.exe", "--nodraw", "--uzdoom", REVIEW / "uzdoom" / "uzdoom.exe", "--dfu", REVIEW / "dfu" / "DaggerfallUnity.exe",
               "--iwad", GAME / "wads" / "DOOM2.WAD", "--uzdoom-cwd", REVIEW / "play", "--log", REVIEW / "play" / "launcher.log"]
    for mod in [MODS / n for n in DRLA] + [REVIEW / "data" / n for n in DATA_MODS] + [REVIEW / "dfitems.pk3", REVIEW / "doomerfall.pk3", REVIEW / "doomerfall-drla.pk3"]:
        command += ["--mod", mod]
    uz = ["-config", REVIEW / "play" / "uzdoom.ini", "-savedir", REVIEW / "play" / "saves", "-dfbridgelog", REVIEW / "play" / "uz.log", "-skill", "3",
          "-ddtowncache", REVIEW / "data" / "cache", "-ddconverter", REVIEW / "data" / "converter" / "DungeonConverter.exe", "-ddarena2", GAME / "DAGGER" / "ARENA2",
          "+vid_fullscreen", "0", "+wipetype", "0", "+map", f"DDT{group:05d}"]
    df = ["-dfbridgelog", REVIEW / "play" / "df.log", "-dfsynctest", GAME / "DAGGER", "-screen-fullscreen", "0", "-screen-width", "1280", "-screen-height", "800"]
    for a in uz:
        command += ["--uzdoom-arg", a]
    for a in df:
        command += ["--dfu-arg", a]
    line = " ".join(q(a) for a in command).replace(here, "%HERE%")
    (REVIEW / "play.bat").write_text(
        "@echo off\r\n"
        f"rem Local war rooms in a real dungeon. {note}\r\n"
        "rem You start in front of the dungeon's door with the Daggerfall test character: press Use (E) on the door to go in.\r\n"
        "set \"HERE=%~dp0\"\r\n"
        "if not exist \"%HERE%play\\saves\" mkdir \"%HERE%play\\saves\"\r\n"
        f"start \"\" {line}\r\n", newline="")
    print("wrote", REVIEW / "play.bat")


def check():
    """DOOM.WAD E1M1 with this kit's UZDoom and no bridge, stock and with the DRLA set, then -norun."""
    runs = REVIEW / "run" / "e1m1"
    runs.mkdir(parents=True, exist_ok=True)
    for label, mods in (("stock", []), ("drla", [str(MODS / n) for n in DRLA])):
        log = runs / f"log-{label}.txt"
        log.unlink(missing_ok=True)
        subprocess.call([sys.executable, QUIET, "--timeout", "60", "--cwd", str(runs), "--", str(REVIEW / "uzdoom" / "uzdoom.exe"), "-iwad", str(GAME / "wads" / "DOOM.WAD"),
                         "-config", str(runs / f"{label}.ini"), "-noautoload", "-skill", "3", *(["-file", *mods] if mods else []), "+logfile", label,
                         "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+vid_fullscreen", "0",
                         "+map", "E1M1", "+wait 140;quit"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        body = read(log)
        print(label, "| E1M1 entered", "E1M1" in body, "| script errors", body.count("Script error"), "| fatal", any(k in body for k in FATAL),
              "| DDWAR lines", body.count("DDWAR"))
    code = subprocess.call([sys.executable, QUIET, "--timeout", "30", "--cwd", str(runs), "--", str(REVIEW / "uzdoom" / "uzdoom.exe"), "-iwad", str(GAME / "wads" / "DOOM.WAD"),
                            "-norun", "-nosound", "-stdout"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("-norun exit", code)


def main():
    argv = sys.argv[1:]
    if not argv:
        sys.exit(__doc__)
    if argv[0] == "assemble":
        assemble()
    elif argv[0] == "demo" and len(argv) > 2:
        demo(int(argv[1]), " ".join(argv[2:]))
    elif argv[0] == "check":
        check()
    elif argv[0] == "candidates":
        candidates(int(argv[1]) if len(argv) > 1 else 20)
    elif argv[0] == "run" and len(argv) > 1:
        stock = "--stock" in argv
        for g in [int(a) for a in argv[1:] if a.isdigit()]:
            done = run_group(g, stock)
            if done == "watched":
                print(f"local war room found and watched in group {g}")
                return
        print("no group gave a local war room with both halves")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
