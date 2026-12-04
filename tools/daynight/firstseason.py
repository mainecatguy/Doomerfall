"""First town after launch in Daggerfall's season (dd_bridge.cpp DD_BridgeWaitSeason, dd_towncache.cpp GetBlocking).

usage: firstseason.py stage OUT
       firstseason.py run OUT NAME UZDOOM [--month M] [--hint LINE] [--seconds S] [--fresh]

stage  copies this worktree's Daggerfall Unity build to OUT/dfu (bridge DLL, settings and data from STAGE below),
       and the stage's town cache to OUT/cache.
run    cold paired launch through the launcher (minimized, private desktop): Doom starts straight on +map DDT07154
       (Gothway Garden), Daggerfall on its sync-test town start; --month sets Daggerfall's month from the first frame
       (-dfsyncmonth; 0 is Morning Star, winter; default is Daggerfall's own Mid Year, summer). No hint line unless
       --hint gives one. Doom screenshots every 4 s; prints the season lines from both logs and the wait Doom took.
Game-derived output stays in OUT.
"""
import argparse
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
STAGE = Path(r"D:\dev\DoomDaggerfall-loop\review\batch23-stage")  # integration's staged install, read only
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map")


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def stage(out):
    sys.path.insert(0, str(REPO / "scripts" / "play"))
    argv, sys.argv = sys.argv, sys.argv[:1]
    import install  # noqa: E402  (only for its registry isolation)
    sys.argv = argv
    dfu = out / "dfu"
    if dfu.exists():
        shutil.rmtree(dfu)
    shutil.copytree(REPO / "daggerfall-unity-master" / "Builds" / "Windows64", dfu, ignore=shutil.ignore_patterns("*.pdb"))
    plugins = dfu / "DaggerfallUnity_Data" / "Plugins" / "x86_64"
    plugins.mkdir(parents=True, exist_ok=True)
    shutil.copy2(STAGE / "dfu" / "DaggerfallUnity_Data" / "Plugins" / "x86_64" / "doomerfall_bridge.dll", plugins / "doomerfall_bridge.dll")
    (dfu / "Portable.txt").write_text("")
    install.isolate_registry(dfu)
    shutil.copytree(STAGE / "dfu" / "PortableAppdata", dfu / "PortableAppdata", ignore=shutil.ignore_patterns("Saves", "Logs"), dirs_exist_ok=True)
    shutil.copytree(STAGE / "data" / "cache", out / "cache", dirs_exist_ok=True)
    print("staged", dfu)


def run(out, name, exe, month, hint, seconds, fresh=False):
    cache = out / "cache"
    if fresh:  # an empty cache: the first place is converted during the launch, as on a first visit
        cache = out / f"cache-{name}"
        shutil.rmtree(cache, ignore_errors=True)
    runs = out / "run"
    shots = runs / f"{name}-shots"
    shutil.rmtree(shots, ignore_errors=True)
    shots.mkdir(parents=True)
    uz_log, df_log, console, launcher = runs / f"{name}-uz.log", runs / f"{name}-df.log", runs / f"log-{name}.txt", runs / f"{name}-launcher.log"
    for path in (uz_log, df_log, console, launcher, runs / f"{name}.ini"):
        path.unlink(missing_ok=True)
    count = 20
    (runs / f"{name}.cfg").write_text("".join(f'alias fsshot{i} "screenshot; wait 140; fsshot{i + 1}"\n' for i in range(count))
                                      + f'alias fsshot{count} ""\nwait 70; fsshot0\n')
    uz = ["-config", str(runs / f"{name}.ini"), "-dfbridgelog", str(uz_log), "-noautoload", "-skill", "3", "-nomonsters",
          "-ddtowncache", str(cache), "-ddconverter", str(STAGE / "data" / "converter" / "DungeonConverter.exe"),
          "-ddarena2", str(GAME / "DAGGER" / "ARENA2"), "+logfile", name, "+vid_fullscreen", "0", "+wipetype", "0",
          "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+screenshot_type", "png",
          "+screenshot_dir", str(shots), "+vid_scalemode", "5", "+vid_scale_customwidth", "960", "+vid_scale_customheight", "540"]
    if hint:
        uz += ["+dd_sky", hint]
    uz += ["+map", "DDT07154", "+exec", f"{name}.cfg"]
    df = ["-dfbridgelog", str(df_log), "-dfsynctest", str(GAME / "DAGGER"), "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "360"]
    if month is not None:
        df += ["-dfsyncmonth", str(month)]
    command = [sys.executable, QUIET, "--timeout", str(seconds + 10), "--", str(STAGE / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
               "--uzdoom", exe, "--dfu", str(out / "dfu" / "DaggerfallUnity.exe"), "--iwad", str(GAME / "wads" / "DOOM2.WAD"),
               "--uzdoom-cwd", str(runs), "--log", str(launcher)]
    for mod in [MODS / n for n in DRLA] + [STAGE / "data" / "ddruntime.pk3", STAGE / "data" / "overworld.pk3", STAGE / "dfitems.pk3",
                                          STAGE / "doomerfall.pk3", STAGE / "doomerfall-drla.pk3"]:
        command += ["--mod", str(mod)]
    for arg in uz:
        command += ["--uzdoom-arg", arg]
    for arg in df:
        command += ["--dfu-arg", arg]
    start = time.time()
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    reason, end = "timeout", start + seconds
    while time.time() < end and proc.poll() is None:
        time.sleep(0.5)
        if any(k in read(console) for k in FATAL):
            reason = "fatal"
            break
    if proc.poll() is None:
        subprocess.call(["taskkill", "/T", "/F", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc.wait()
    print("stopped:", reason, f"after {time.time() - start:.0f} s")
    for line in read(df_log).splitlines():
        if "world look" in line or "sync test" in line:
            print("df", line[:200])
            if "world look" in line:
                break  # the first one is the one that matters
    for line in read(uz_log).splitlines():
        if "first place" in line or "attached" in line or "Daggerfall is live" in line:
            print("uz", line[:200])
    for line in read(console).splitlines():
        if re.match(r"DDTCACHE (season|.*T07154)|DDWEATHER from|DDTCACHE dir", line) or any(k in line for k in FATAL):
            print("uz", line[:200])
    print("screenshots:", len(list(shots.glob("*.png"))), "in", shots)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["stage", "run"])
    ap.add_argument("out")
    ap.add_argument("name", nargs="?")
    ap.add_argument("uzdoom", nargs="?")
    ap.add_argument("--month", type=int)
    ap.add_argument("--hint")
    ap.add_argument("--seconds", type=int, default=60)
    ap.add_argument("--fresh", action="store_true", help="empty town cache (OUT/cache-NAME)")
    a = ap.parse_args()
    if a.command == "stage":
        stage(Path(a.out))
    else:
        run(Path(a.out), a.name, a.uzdoom, a.month, a.hint, a.seconds, a.fresh)
