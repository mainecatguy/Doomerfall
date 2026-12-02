"""Paired entry zone check: enters real dungeons through their town doors with both games and reports what is near the
player at arrival (entry_paired_harness.zs) and the placer's own entry zone count ("DDENC entry zone" line).

usage: entry_paired.py assemble KIT | run GROUP [GROUP ...] | check | demo GROUP

assemble copies Daggerfall Unity, the launcher, dfitems.pk3 and the data folder from another review kit KIT built from
the same bridge (this goal changes neither), and puts this checkout's UZDoom (its lane build tree) and doomerfall pk3s
next to them in review\\entryroom. run enters each GROUP's dungeon (ddruntime.groups.tsv) from its town door; a group
passes when the placer measured a zone, no mook of a placement outside the zone stands in it, and no monster still on
a spawn point within 500 units of the arrival point can see the player, unless it is one of the zone's own capped
placements (the placer's of-zone-placements count). Monsters that walked there after spawning are listed, not failed. check runs DOOM.WAD E1M1 stock and with DRLA, and -norun.
"""
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "tools" / "runtime_dungeons"))
from run_entries import ddt_lumps, convert  # noqa: E402

REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\entryroom")
LANE_UZ = Path(r"D:\dev\DoomDaggerfall-build\passiveguards-uz2\Release")
SOUND_DLLS = Path(r"D:\dev\DoomDaggerfall-build\uzdoom-launcher\Release")
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
DATA_MODS = ("ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3")
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map", "errors while parsing")


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def assemble(kit):
    kit = Path(kit)
    REVIEW.mkdir(parents=True, exist_ok=True)
    for name in ("dfu", "data"):
        shutil.rmtree(REVIEW / name, ignore_errors=True)
        shutil.copytree(kit / name, REVIEW / name, ignore=shutil.ignore_patterns("Player*.log", "Saves"))
    for name in ("doomerfall-launcher.exe", "dfitems.pk3"):
        shutil.copy2(kit / name, REVIEW / name)
    shutil.rmtree(REVIEW / "uzdoom", ignore_errors=True)
    shutil.copytree(LANE_UZ, REVIEW / "uzdoom", ignore=shutil.ignore_patterns("*.pdb", "*.ini", "*.log"))
    for dll in ("sndfile.dll", "soft_oal.dll"):
        if (SOUND_DLLS / dll).exists():
            shutil.copy2(SOUND_DLLS / dll, REVIEW / "uzdoom" / dll)
    build = REPO / "scripts" / "doomerfall" / "build_pk3.py"
    subprocess.check_call([sys.executable, str(build), str(REVIEW / "doomerfall.pk3")], stdout=subprocess.DEVNULL)
    subprocess.check_call([sys.executable, str(build), "--drla", str(REVIEW / "doomerfall-drla.pk3")], stdout=subprocess.DEVNULL)
    print("assembled", REVIEW)


def town_door(group):
    data, cache = REVIEW / "data", REVIEW / "data" / "cache"
    town = cache / f"T{group:05d}W.ddt"  # the test character's date is in winter
    if not town.exists():
        convert(data / "converter" / "DungeonConverter.exe", group, town, REVIEW / "work" / f"T{group}", winter=True)
    doors = [l.split() for l in ddt_lumps(town)["DDDOORS"].decode().splitlines() if l.strip()]
    dungeon = [d for d in doors if d[0] == "1"]
    return min(dungeon, key=lambda d: float(d[5])) if dungeon else None


def launch(group, out, extra_mods, uz_tail, df_args, timeout, minimized=True):
    data = REVIEW / "data"
    uz = ["-config", str(out / "uz.ini"), "-savedir", str(out / "saves"), "-dfbridgelog", str(out / "uz.log"), "-ddtowncache", str(data / "cache"),
          "-ddconverter", str(data / "converter" / "DungeonConverter.exe"), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"), "-noautoload", "-skill", "3",
          "+vid_fullscreen", "0", "+wipetype", "0", *uz_tail, "+map", f"DDT{group:05d}"]
    command = [str(REVIEW / "doomerfall-launcher.exe"), *(["--minimized"] if minimized else []), "--nodraw",
               "--uzdoom", str(REVIEW / "uzdoom" / "uzdoom.exe"), "--dfu", str(REVIEW / "dfu" / "DaggerfallUnity.exe"), "--iwad", str(GAME / "wads" / "DOOM2.WAD"),
               "--uzdoom-cwd", str(out), "--log", str(out / "launcher.log")]
    for mod in [MODS / n for n in DRLA] + [data / n for n in DATA_MODS] + [REVIEW / "dfitems.pk3", REVIEW / "doomerfall.pk3", REVIEW / "doomerfall-drla.pk3"] + extra_mods:
        command += ["--mod", str(mod)]
    for a in uz:
        command += ["--uzdoom-arg", a]
    for a in df_args:
        command += ["--dfu-arg", a]
    return command


def run_group(group):
    out = REVIEW / "run" / f"g{group}"
    shutil.rmtree(out, ignore_errors=True)
    (out / "saves").mkdir(parents=True)
    door = town_door(group)
    if not door:
        print(f"group {group}: no dungeon door")
        return False
    with zipfile.ZipFile(out / "harness.pk3", "w") as z:
        z.writestr("zscript.txt", (HERE / "entry_paired_harness.zs").read_text().replace("@DOOR@", ", ".join(door[3:8])))
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "EZHarness" }\n')
    console = out / "log-console.txt"
    timeout = 200
    tail = ["+logfile", "console", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+dd_debugmessages", "0"] + (["+set", "dd_enc_log", "1"] if "--enclog" in sys.argv else [])
    df = ["-dfbridgelog", str(out / "df.log"), "-dfsynctest", str(GAME / "DAGGER"), "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "360"]
    command = [sys.executable, QUIET, "--timeout", str(timeout), "--"] + launch(group, out, [out / "harness.pk3"], tail, df, timeout)
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    reason, end = "timeout", time.time() + timeout + 3
    while time.time() < end and proc.poll() is None:
        time.sleep(0.25)
        body = read(console)
        if any(k in body for k in FATAL) or 'Script error, "harness' in body:
            reason = "fatal"
            break
        if "EZDONE" in body:
            reason = "finished"
            time.sleep(1)
            break
    if proc.poll() is None:
        subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc.wait()
    body = read(console) + "\n" + read(out / "uz.log")
    print(f"group {group}: dungeon map {door[1]}, stopped: {reason}")
    seen = set()
    for line in body.splitlines():
        if line.startswith(("EZ", "DDENC facts", "DDENC plan", "DDENC entry", "DDENC placer")) or "DDENC entry zone" in line or any(k in line for k in FATAL):
            if line not in seen:
                seen.add(line)
                print("  ", line[:300])
    zone = re.search(r"DDENC entry zone exits (\d+) \((\d+) on the walk grid\) seeds (\d+) nodes (\d+) .* placements (\d+) .* of-others (\d+)", body)
    own = re.search(r"of-zone-placements (\d+)", body)
    arrive = re.search(r"EZARRIVE .* within500 (\d+) seeing (\d+)", body)
    ok = bool(zone and arrive and int(zone.group(4)) > 0 and int(zone.group(6)) == 0 and int(arrive.group(2)) <= int(own.group(1)))
    print(f"group {group}:", "PASS" if ok else "FAIL")
    return ok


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
        print(label, "| E1M1 entered", "E1M1" in body, "| fatal", any(k in body for k in FATAL), "| DDENC lines", body.count("DDENC"))
    code = subprocess.call([sys.executable, QUIET, "--timeout", "30", "--cwd", str(runs), "--", str(REVIEW / "uzdoom" / "uzdoom.exe"), "-iwad", str(GAME / "wads" / "DOOM.WAD"),
                            "-norun", "-nosound", "-stdout"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("-norun exit", code)


def demo(group):
    """play.bat: the play launch at this group's dungeon door, in a window, with no harness."""
    command = launch(group, REVIEW / "play", [], [], ["-dfbridgelog", str(REVIEW / "play" / "df.log"), "-dfsynctest", str(GAME / "DAGGER"),
                     "-screen-fullscreen", "0", "-screen-width", "1280", "-screen-height", "800"], 0, minimized=False)
    here = str(REVIEW) + "\\"
    line = " ".join(f'"{a}"' if (" " in a or "\\" in a) else a for a in command).replace(here, "%HERE%")
    line = line.replace(str(REVIEW / "play" / "uz.ini"), "%HERE%play\\uzdoom.ini")
    (REVIEW / "play.bat").write_text(
        "@echo off\r\n"
        "rem A safe dungeon entrance. You start at the door of a dungeon with the Daggerfall test character: press Use (E)\r\n"
        "rem on the door to go in. Nothing should be close to the way in (at most a small group); the full-strength\r\n"
        "rem packs start further in, past the first door or about 500 units of walking.\r\n"
        "set \"HERE=%~dp0\"\r\n"
        "if not exist \"%HERE%play\\saves\" mkdir \"%HERE%play\\saves\"\r\n"
        f"start \"\" {line}\r\n", newline="")
    print("wrote", REVIEW / "play.bat")


def main():
    argv = sys.argv[1:]
    if argv[:1] == ["assemble"] and len(argv) == 2:
        assemble(argv[1])
    elif argv[:1] == ["run"]:
        results = {g: run_group(g) for g in [int(a) for a in argv[1:] if a.isdigit()]}
        print("ALL PASS" if all(results.values()) else f"FAILED: {[g for g, ok in results.items() if not ok]}")
    elif argv[:1] == ["check"]:
        check()
    elif argv[:1] == ["demo"] and len(argv) == 2:
        demo(int(argv[1]))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
