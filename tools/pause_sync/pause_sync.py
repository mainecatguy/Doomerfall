r"""Pause sync: Doom's pauses hold Daggerfall's clock, poison and HP, and both games carry on together afterwards.

usage: pause_sync.py assemble
       pause_sync.py pause MODE [window|crash] [--timeout S]   MODE: menu | console | game | background | menuhang
                                                                 | menusave (a save as the pause ends)
                                                                 | menuload (a load from Doom's menu; run menusave first)
       pause_sync.py dfwindow [--timeout S]     Daggerfall opens windows by itself (-dfownwindowtest): Doom stands still
       pause_sync.py travel                     fast travel to unconverted Aldingford, its conversion slowed by 40 s

assemble  copies this lane's UZDoom (DoomDaggerfall-build\uzdoom-pausesync), Daggerfall Unity build, bridge and launcher
          (DoomDaggerfall-build\pausesync) into REVIEW, in tools/fast_travel_arrival/run_unconverted.py's layout, with the
          runtime package, overworld and converter of review\townspeople-hangouts.
pause     the overworld (DDOVER01) paired with -dfsynctest. Once Daggerfall plays, Doom's -dfbridgetestpause enters the
          pause for 6 s and leaves it; Daggerfall's -dfloadingpausetest poisons the player at the hold and logs its clock,
          HP and poison across it, then the poison's first tick after it (Daggerfall running again).
Every launch is on a private desktop through quiet_run.py, with a private config, and stops on a fatal error.
"""
import json
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\pause-sync")
BUILD = Path(r"D:\dev\DoomDaggerfall-build")
KIT_DATA = Path(r"D:\dev\DoomDaggerfall-loop\review\townspeople-hangouts\data")
SOUND = Path(r"D:\dev\DoomDaggerfall-loop\review\findnpc-stage\uzdoom")
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM2.WAD"
DAGGER = r"D:\dev\DoomDaggerfall\GameResources\DAGGER"
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map")


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def assemble():
    sys.path.insert(0, str(REPO / "scripts" / "play"))
    argv, sys.argv = sys.argv, sys.argv[:1]
    import install  # noqa: E402  (registry isolation of the Daggerfall copy)
    sys.argv = argv
    REVIEW.mkdir(parents=True, exist_ok=True)
    for name, source in (("uzdoom", BUILD / "uzdoom-pausesync" / "Release"), ("dfu", REPO / "daggerfall-unity-master" / "Builds" / "Windows64"),
                         ("doomerfall", REPO / "mods" / "doomerfall" / "src"), ("converter", KIT_DATA / "converter")):
        shutil.rmtree(REVIEW / name, ignore_errors=True)
        shutil.copytree(source, REVIEW / name, ignore=shutil.ignore_patterns("*.pdb", "*.ini", "*_BackUpThisFolder_ButDontShipItWithYourGame"))
    for extra in ("sndfile.dll", "soft_oal.dll", "fm_banks", "soundfonts"):
        source = SOUND / extra
        if source.is_dir():
            shutil.copytree(source, REVIEW / "uzdoom" / extra, dirs_exist_ok=True)
        elif source.exists():
            shutil.copy2(source, REVIEW / "uzdoom" / extra)
    plugins = REVIEW / "dfu" / "DaggerfallUnity_Data" / "Plugins" / "x86_64"
    plugins.mkdir(parents=True, exist_ok=True)
    shutil.copy2(BUILD / "pausesync" / "bridge" / "Release" / "doomerfall_bridge.dll", plugins / "doomerfall_bridge.dll")
    (REVIEW / "dfu" / "Portable.txt").write_text("")
    install.isolate_registry(REVIEW / "dfu")
    shutil.copy2(BUILD / "pausesync" / "launcher" / "Release" / "doomerfall-launcher.exe", REVIEW / "doomerfall-launcher.exe")
    for pk3 in ("ddruntime.pk3", "overworld.pk3"):
        shutil.copy2(KIT_DATA / pk3, REVIEW / pk3)
    (REVIEW / "town-cache").mkdir(exist_ok=True)
    print("assembled", REVIEW)


def launch(name, uz_extra, df_extra, timeout, done):
    run = REVIEW / "run"
    run.mkdir(exist_ok=True)
    uz_log, df_log, console, launcher = run / f"{name}-uz.log", run / f"{name}-df.log", run / f"log-{name}.txt", run / f"{name}-launcher.log"
    for path in (uz_log, df_log, console, launcher, run / f"{name}.ini"):
        path.unlink(missing_ok=True)
    uz = ["-config", str(run / f"{name}.ini"), "-savedir", str(run / "saves"), "-dfbridgelog", str(uz_log),
          "-ddtowncache", str(REVIEW / "town-cache"), "-ddconverter", str(REVIEW / "converter" / "DungeonConverter.exe"),
          "-ddarena2", DAGGER + r"\ARENA2", "-noautoload", "-skill", "3", "+logfile", name, "+map", "DDOVER01",
          "+vid_fullscreen", "0", "+wipetype", "0", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
          "+vid_lowerinbackground", "0"] + uz_extra
    df = ["-dfbridgelog", str(df_log), "-dfsynctest", DAGGER, "-screen-fullscreen", "0", "-screen-width", "640", "-screen-height", "360"] + df_extra
    command = [sys.executable, QUIET, "--timeout", str(timeout), "--", str(REVIEW / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
               "--uzdoom", str(REVIEW / "uzdoom" / "uzdoom.exe"), "--dfu", str(REVIEW / "dfu" / "DaggerfallUnity.exe"), "--iwad", IWAD,
               "--mod", str(REVIEW / "ddruntime.pk3"), "--mod", str(REVIEW / "overworld.pk3"), "--mod", str(REVIEW / "doomerfall"),
               "--uzdoom-cwd", str(run), "--log", str(launcher)]
    for arg in uz:
        command += ["--uzdoom-arg", arg]
    for arg in df:
        command += ["--dfu-arg", arg]
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    stop, end = "timeout", time.time() + timeout + 3
    try:
        while time.time() < end and proc.poll() is None:
            time.sleep(0.5)
            if any(k in read(console) for k in FATAL):
                stop = "fatal"
                break
            if done(read(uz_log), read(df_log)):
                stop = "done"
                time.sleep(2)
                break
    finally:
        if proc.poll() is None:  # only this run's own process tree, by its id
            subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            proc.wait()
    print("stopped:", stop)
    return read(uz_log), read(df_log), read(console)


def field(line, key):
    m = re.search(key + r"=(-?\d+)", line)
    return int(m.group(1)) if m else None


def kill_doom_when_held(name):
    """A done-check that ends this run's own UZDoom (by the pid its launcher logged) once Daggerfall is held."""
    state = {"killed": False}

    def check(uz, df):
        if not state["killed"] and "Daggerfall held" in df:
            m = re.search(r"started UZDoom pid (\d+)", read(REVIEW / "run" / f"{name}-launcher.log"))
            if m:
                subprocess.call(["taskkill", "/F", "/T", "/PID", m.group(1)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                state["killed"] = True
                print("killed UZDoom pid", m.group(1), "while Daggerfall was held")
        return "poison after the release" in df
    return check


def pause(mode, timeout, variant=None):
    """variant: None; "window" (Daggerfall also opens its own windows during the pause, -dfownwindowtest); "crash"
    (Doom is killed while Daggerfall is held for its pause: Daggerfall must resume on its own)."""
    name = "pause-" + mode + ("-" + variant if variant else "")
    df_extra = ["-dfloadingpausetest"] + (["-dfownwindowtest"] if variant == "window" else [])
    done = kill_doom_when_held(name) if variant == "crash" else (lambda u, d: "poison after the release" in d)
    if mode == "menuload":  # the load replaces the poison; a second save 8 s later shows the clock running instead
        done = lambda u, d: "committed (both games saved)" in u.split("saving ddpausetest-after")[-1] and "saving ddpausetest-after" in u
        (REVIEW / "run" / "saves" / "ddpausetest-after.zds").unlink(missing_ok=True)
    uz, df, con = launch(name, ["-dfbridgetestpause", mode], df_extra, timeout, done)
    if mode == "menuload":
        return menuload_check(uz, df)
    if variant == "crash":
        for line in df.splitlines():
            if "pause: " in line or "loadingpausetest" in line or "stale" in line:
                print("df", line.strip()[:240])
        ok = "Daggerfall resumed" in df and "poison after the release" in df
        print("result:", "PASS" if ok else "FAIL")
        return 0 if ok else 1
    for line in con.splitlines():
        if any(k in line for k in FATAL):
            print("console", line[:200])
    ul = uz.splitlines()
    begin = next((i for i, l in enumerate(ul) if "test pause" in l and "begin" in l), None)
    end = next((i for i, l in enumerate(ul) if "test pause" in l and ": end" in l), None)
    ok = begin is not None and end is not None
    if ok:
        held = [l for l in ul[begin:end] if "heartbeat=" in l]
        after = [l for l in ul[end:] if "heartbeat=" in l]
        if len(held) >= 2:
            print("doom during the pause: maptime +%d, Daggerfall frames (df_value) +%d" % (
                field(held[-1], "maptime") - field(held[0], "maptime"), field(held[-1], "df_value") - field(held[0], "df_value")))
        if after:
            print("doom after the pause: maptime", field(after[0], "maptime"), "->", field(after[-1], "maptime"))
    for line in df.splitlines():
        if "pause: " in line or "loadingpausetest" in line or "loading: " in line:
            print("df", line.strip()[:240])
    released = re.search(r"released after (\d+) ms, clock \d+ \(changed (-?\d+) s\), hp -?\d+ \(changed (-?\d+)\).*poison (.+) \(at the hold (.+)\)", df)
    tick = re.search(r"poison after the release: (.+) -> (.+) after ([\d.]+) s", df)
    if not released:
        print("result: FAIL, Daggerfall saw no hold")
        return 1
    clock, hp = int(released.group(2)), int(released.group(3))
    still = clock == 0 and hp == 0 and released.group(4) == released.group(5)
    moved = tick is not None and tick.group(1) != tick.group(2)
    print("check: clock, HP and poison unchanged across the hold:", still, "| clock moved again after it (poison ticked):", moved)
    ok = ok and still and moved
    print("result:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def game_time(save):
    """Daggerfall's world clock (seconds) inside a Doomerfall save bundle."""
    with zipfile.ZipFile(save) as z:
        return json.loads(z.read("doomerfall/daggerfall/SaveInfo.txt").decode("utf-8-sig"))["dateAndTime"]["gameTime"]


def menuload_check(uz, df):
    """A load from Doom's menu ends the pause. Daggerfall must not stay paused after it: its clock in a save made 8 s
    after the load is later than in the loaded save (written by `pause menusave`)."""
    for line in df.splitlines():
        if "pause: " in line or "load 1:" in line or "loadingpausetest: released" in line:
            print("df", line.strip()[:240])
    for line in uz.splitlines():
        if "test pause" in line or "load 1: both games resumed" in line or "committed" in line:
            print("doom", line.strip()[:200])
    saves = REVIEW / "run" / "saves"
    loaded, after = saves / "ddpausetest.zds", saves / "ddpausetest-after.zds"
    if not after.exists():
        print("result: FAIL, no save after the load")
        return 1
    a, b = game_time(loaded), game_time(after)
    resumed = "load 1: both games ready, resuming" in df and "paused False" in df.split("both games ready, resuming")[-1].splitlines()[0]
    print("check: Daggerfall clock in the loaded save %d, in the save 8 s after the load %d (moved %d game s); resumed unpaused: %s" % (a, b, b - a, resumed))
    ok = resumed and b > a
    print("result:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def dfwindow(timeout):
    uz, df, con = launch("dfwindow", [], ["-dfownwindowtest"], timeout, lambda u, d: "ownwin: done" in d or "ownwin: finished" in d)
    rows = re.findall(r"ui: closed \(([^)]*)\), (\d+) frames shown, maptime (-?\d+) then (-?\d+)", uz)
    for why, frames, a, b in rows:
        print(f"doom: Daggerfall window closed ({why}), {frames} frames shown, maptime {a} then {b}")
    for line in df.splitlines():
        if "ownwin: " in line:
            print("df", line.strip()[:200])
    ok = bool(rows) and all(a == b for _, _, a, b in rows)
    print("result:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def travel():
    return subprocess.call([sys.executable, str(REPO / "tools" / "fast_travel_arrival" / "run_unconverted.py"), "--slow", "7073", "40",
                            "--dfu-flag", "-dfloadingpausetest", str(REVIEW), "travel", "234,156", "200"])


def main():
    args = sys.argv[1:]
    timeout = 120
    if "--timeout" in args:
        at = args.index("--timeout")
        timeout = int(args[at + 1])
        del args[at:at + 2]
    if args[0] == "assemble":
        assemble()
        return 0
    if args[0] == "pause":
        return pause(args[1], timeout, args[2] if len(args) > 2 else None)
    if args[0] == "dfwindow":
        return dfwindow(timeout)
    if args[0] == "travel":
        return travel()
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main())
