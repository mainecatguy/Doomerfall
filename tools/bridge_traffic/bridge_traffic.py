"""Tests the bridge traffic of a long Doom loading hold, and of townspeople standing in a city.

usage: bridge_traffic.py assemble | run NAME [HOLD_MS [HOUR]] | report NAME
assemble copies the paired kit review\\town-corpses (data, portable Daggerfall Unity, launcher), then puts this checkout's
UZDoom (D:\\dev\\DoomDaggerfall-build\\bridge-traffic\\uzdoom), bridge dll, Daggerfall Unity build and doomerfall.pk3 in
review\\bridge-traffic.
run starts Gothway at noon (nothing else to do: the player stands still) and, with HOLD_MS, UZDoom's test flag
-ddloadinghold holds the game and blocks its main thread that long, 20 s into the map. Runs on a private desktop.
report prints the traffic lines of the run: Daggerfall's "town traffic" lines, the bridge status lines (outbox,
outbox_peak, refused) and the hold lines of both games.
"""
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\bridge-traffic")
SOURCE = Path(r"D:\dev\DoomDaggerfall-loop\review\town-corpses")
BUILD = Path(r"D:\dev\DoomDaggerfall-build\bridge-traffic")
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
GROUP = 7154
DUNGEON = ("ddruntime.pk3", "overworld.pk3", "privateershold.wad", "privateershold_mesh.pk3", "privateershold_doors.pk3")
FATAL = ("DIED WITH FATAL", "errors while parsing", "VM execution aborted", "Execution could not continue", "Unable to open map")


# Puts the player in town in front of a building door (the map's own start is outside the location), once Daggerfall has
# synced, and stands still and godlike there, as tools/townspeople_doors does.
HARNESS = """version "4.10"
class BTHarness : EventHandler
{
    static const double DOORDATA[] = { @DOOR@ };
    int placed;
    override void WorldTick()
    {
        if (!playeringame[0] || !players[0].mo) return;
        let p = players[0].mo;
        p.bNOTARGET = true;
        players[0].cheats |= CF_GODMODE;
        if (placed >= 105) return;
        if (level.maptime < 8 || CVar.FindCVar("dd_sync_df_phase").GetInt() != 3) return;
        vector2 normal = (DOORDATA[3], DOORDATA[4]);
        p.SetOrigin(((DOORDATA[0], DOORDATA[1]) + normal * 64, DOORDATA[2]), false);
        p.vel = (0, 0, 0);
        p.angle = atan2(normal.y, normal.x);
        placed++;
    }
}
"""


def harness(runs):
    sys.path.insert(0, str(REPO / "tools" / "town_corpses"))
    import town_corpses
    door = town_corpses.tavern_door()
    path = runs / "harness.pk3"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("zscript.txt", HARNESS.replace("@DOOR@", ", ".join(door[3:8])))
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "BTHarness" }\n')
    return path


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def assemble():
    REVIEW.mkdir(parents=True, exist_ok=True)
    for name in ("uzdoom", "dfu"):
        shutil.rmtree(REVIEW / name, ignore_errors=True)
    if not (REVIEW / "data").exists():
        shutil.copytree(SOURCE / "data", REVIEW / "data")
    ignore = shutil.ignore_patterns("*.pdb", "*.ilk", "*.lib", "*.exp", "Player*.log")
    shutil.copytree(BUILD / "uzdoom" / "Release", REVIEW / "uzdoom", ignore=ignore)
    shutil.copytree(REPO / "daggerfall-unity-master" / "Builds" / "Windows64", REVIEW / "dfu", ignore=ignore)
    shutil.copy2(SOURCE / "dfitems.pk3", REVIEW / "dfitems.pk3")
    shutil.copy2(BUILD / "launcher" / "Release" / "doomerfall-launcher.exe", REVIEW / "doomerfall-launcher.exe")
    shutil.copy2(BUILD / "bridge" / "Release" / "doomerfall_bridge.dll", REVIEW / "dfu" / "DaggerfallUnity_Data" / "Plugins" / "x86_64")
    shutil.copy2(SOURCE / "dfu" / "Portable.txt", REVIEW / "dfu")
    shutil.copytree(SOURCE / "dfu" / "PortableAppdata", REVIEW / "dfu" / "PortableAppdata", dirs_exist_ok=True)
    subprocess.check_call([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(REVIEW / "doomerfall.pk3")])
    play = REVIEW / "play"
    play.mkdir(exist_ok=True)
    harness(play)
    mods = " ".join(f'--mod "%HERE%data\\{n}"' for n in DUNGEON) + ' --mod "%HERE%dfitems.pk3" --mod "%HERE%doomerfall.pk3"'
    (REVIEW / "play.bat").write_text(
        "@echo off\r\n"
        "rem Gothway at noon: townspeople walk the streets. Standing still, the log (play\\df.log) shows a few events a second\r\n"
        "rem instead of the whole list twice a second, and the \\"Doom is told of N people\\" lines in df.log match the people in Doom.\r\n"
        'set "HERE=%~dp0"\r\n'
        f'set "G={GAME}"\r\n'
        f'start "" "%HERE%doomerfall-launcher.exe" --uzdoom "%HERE%uzdoom\\uzdoom.exe" --dfu "%HERE%dfu\\DaggerfallUnity.exe" --iwad "%G%\\wads\\DOOM2.WAD" --uzdoom-cwd "%HERE%play" --log "%HERE%play\\launcher.log" '
        f'{mods} '
        '--uzdoom-arg -config --uzdoom-arg "%HERE%play\\uzdoom.ini" --uzdoom-arg -savedir --uzdoom-arg "%HERE%play" --uzdoom-arg -dfbridgelog --uzdoom-arg "%HERE%play\\uz.log" '
        '--uzdoom-arg -ddtowncache --uzdoom-arg "%HERE%data\\cache" --uzdoom-arg -ddconverter --uzdoom-arg "%HERE%data\\converter\\DungeonConverter.exe" '
        '--uzdoom-arg -file --uzdoom-arg "%HERE%play\\harness.pk3" '
        '--uzdoom-arg -ddarena2 --uzdoom-arg "%G%\\DAGGER\\ARENA2" --uzdoom-arg +map --uzdoom-arg DDT07154 '
        '--dfu-arg -dfbridgelog --dfu-arg "%HERE%play\\df.log" --dfu-arg -dfsynctest --dfu-arg "%G%\\DAGGER" --dfu-arg -dftownhour --dfu-arg 12\r\n', newline="")
    print("assembled", REVIEW)


def run(name, hold_ms, hour=12):
    runs = REVIEW / "run" / name
    shutil.rmtree(runs, ignore_errors=True)
    (runs / "saves").mkdir(parents=True)
    command = [str(REVIEW / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
               "--uzdoom", str(REVIEW / "uzdoom" / "uzdoom.exe"), "--dfu", str(REVIEW / "dfu" / "DaggerfallUnity.exe"),
               "--iwad", str(GAME / "wads" / "DOOM2.WAD"), "--uzdoom-cwd", str(runs), "--log", str(runs / "launcher.log")]
    for mod in [REVIEW / "data" / n for n in DUNGEON] + [REVIEW / "dfitems.pk3", REVIEW / "doomerfall.pk3"]:
        command += ["--mod", str(mod)]
    uz = ["-config", str(runs / "uzdoom.ini"), "-savedir", str(runs / "saves"), "-dfbridgelog", str(runs / "uz.log"), "-skill", "3",
          "-ddtowncache", str(REVIEW / "data" / "cache"), "-ddconverter", str(REVIEW / "data" / "converter" / "DungeonConverter.exe"),
          "-ddarena2", str(GAME / "DAGGER" / "ARENA2"), "-noactivate", "-nosound", "-noautoload", "+logfile", "console", "+wipetype", "0",
          "-file", str(harness(runs)), "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+map", f"DDT{GROUP:05d}"]
    if hold_ms:
        uz += ["-ddloadinghold", str(hold_ms)]
    df = ["-dfbridgelog", str(runs / "df.log"), "-dfsynctest", str(GAME / "DAGGER"), "-screen-fullscreen", "0", "-screen-width", "640",
          "-screen-height", "360", "-dfmute", "-dftownhour", str(hour)]
    for arg in uz:
        command += ["--uzdoom-arg", arg]
    for arg in df:
        command += ["--dfu-arg", arg]
    seconds = 80 + hold_ms // 1000
    proc = subprocess.Popen([sys.executable, QUIET, "--timeout", str(seconds + 15), "--"] + command,
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    reason, end = "timeout", time.time() + seconds
    while time.time() < end and proc.poll() is None:
        time.sleep(0.5)
        body = read(runs / "console.txt") + read(runs / "uz.log")
        if any(k in body for k in FATAL):
            reason = "fatal"
            break
    if proc.poll() is None:
        subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc.wait()
    print("stopped:", reason)
    report(name)


def report(name):
    runs = REVIEW / "run" / name
    last = ""
    for line in read(runs / "df.log").splitlines():
        if "frame=" in line:   # the bridge status line: print it when the outbox numbers change
            tail = line[line.index("outbox=") :].split(" pump_frames")[0] + line[line.index("outbox_peak=") :]
            if tail != last:
                print("DF", line[:12], "uz_phase=" + line.split("uz_phase=")[1].split()[0], tail)
                last = tail
        elif any(k in line for k in ("town traffic", "town:", "loading:", "exception", "Exception")):
            print("DF", line[:260])
    for line in (read(runs / "uz.log") + read(runs / "log-console.txt")).splitlines():
        if any(k in line for k in ("loading", "DDTOWNSFOLK")):
            print("UZ", line[:200])


if __name__ == "__main__":
    argv = sys.argv
    if len(argv) > 1 and argv[1] == "assemble":
        assemble()
    elif len(argv) > 2 and argv[1] == "run":
        run(argv[2], int(argv[3]) if len(argv) > 3 else 0, float(argv[4]) if len(argv) > 4 else 12)
    elif len(argv) > 2 and argv[1] == "report":
        report(argv[2])
    else:
        sys.exit(__doc__)
