"""Fast travel to a town Doom has never converted, paired, on a private desktop, then checks both engines agree.

usage: run_unconverted.py [--slow GROUP SECONDS] [--dfu-flag FLAG ...] <review folder> <name> <pixel x,y> [timeout s]
The review folder has run_travel.py's layout (uzdoom, dfu, ddruntime.pk3, overworld.pk3, doomerfall, converter,
doomerfall-launcher.exe). Its town-cache folder is emptied first, so the destination converts during the trip (39-57 s
was seen, longer than Daggerfall's old fixed 30 s wait). Doom opens the travel map through its real command
(-dfuitest 2) and Daggerfall's -dftraveltest presses Begin on its own travel pop-up, so no window messages are needed.
Afterwards it checks the logs: Daggerfall waited for Doom, never followed Doom's old position, and both engines are on
the destination's map pixel at the end. Stops at once on a fatal error.
"""
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM2.WAD"
DAGGER = r"D:\dev\DoomDaggerfall\GameResources\DAGGER"
FATAL = ("Fatal", "FATAL", "VM execution aborted", "Script error")
SETTLE_S = 6  # after Doom's arrival, so Daggerfall's periodic status line shows the final pixels


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def main():
    args = sys.argv[1:]
    slow = None
    if "--slow" in args:  # --slow GROUP SECONDS: that town's conversion takes SECONDS longer, as on a slow or busy PC.
        at = args.index("--slow")
        slow = (int(args[at + 1]), int(args[at + 2]))
        del args[at:at + 3]
    dfu_extra = []
    while "--dfu-flag" in args:  # --dfu-flag FLAG: one more Daggerfall argument, such as -dfloadingpausetest
        at = args.index("--dfu-flag")
        dfu_extra.append(args[at + 1])
        del args[at:at + 2]
    review, name, dest = Path(args[0]).resolve(), args[1], args[2]
    timeout = int(args[3]) if len(args) > 3 else 200
    converter = review / "converter" / "DungeonConverter.exe"
    if slow:  # Doom starts the converter by command line, so a batch file can stand in for it.
        wrapper = review / "slow_converter.cmd"
        wrapper.write_text("@echo off\r\n"
                           f"if \"%2\"==\"{slow[0]}\" ping -n {slow[1] + 1} 127.0.0.1 >nul\r\n"
                           f"\"{converter}\" %*\r\n")
        converter = wrapper
    cache = review / "town-cache"
    if cache.is_symlink() or (cache.exists() and not cache.is_dir()):
        sys.exit("town-cache must be a plain folder this test owns")
    shutil.rmtree(cache, ignore_errors=True)
    cache.mkdir()
    run = review / "run"
    run.mkdir(exist_ok=True)
    uz_log, df_log, console, launcher = run / f"{name}-uz.log", run / f"{name}-df.log", run / f"log-{name}.txt", run / f"{name}-launcher.log"
    for path in (uz_log, df_log, console, launcher):
        path.unlink(missing_ok=True)

    uz_args = ["-config", str(run / f"{name}.ini"), "-savedir", str(run / "saves"), "-dfbridgelog", str(uz_log), "-dfuitest", "2",
               "-ddtowncache", str(cache), "-ddconverter", str(converter),
               "-ddarena2", DAGGER + r"\ARENA2", "-noautoload", "-skill", "3", "+logfile", name, "+map", "DDOVER01",
               "+vid_fullscreen", "0", "+wipetype", "0",
               "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0"]
    dfu_args = ["-dfbridgelog", str(df_log), "-dfsynctest", DAGGER, "-dftraveltest", dest,
                "-screen-fullscreen", "0", "-screen-width", "1280", "-screen-height", "800"] + dfu_extra
    command = [sys.executable, QUIET, "--timeout", str(timeout), "--", str(review / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
               "--uzdoom", str(review / "uzdoom" / "uzdoom.exe"), "--dfu", str(review / "dfu" / "DaggerfallUnity.exe"), "--iwad", IWAD,
               "--mod", str(review / "ddruntime.pk3"), "--mod", str(review / "overworld.pk3"), "--mod", str(review / "doomerfall"),
               "--uzdoom-cwd", str(run), "--log", str(launcher)]
    for arg in uz_args:
        command += ["--uzdoom-arg", arg]
    for arg in dfu_args:
        command += ["--dfu-arg", arg]

    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    deadline, stop = time.time() + timeout, "timeout"
    try:
        while time.time() < deadline and proc.poll() is None:
            if any(k in read(console) for k in FATAL):
                stop = "fatal error"
                break
            df = read(df_log)
            # The old build stops waiting at 30 s: then wait for Doom's own arrival (DDTRAVEL prints once it has converted).
            if "travel: Doom reached" in df or ("did not arrive after fast travel" in df and "DDTRAVEL" in read(console)):
                stop = "travel ended"
                time.sleep(SETTLE_S)
                break
            time.sleep(0.25)
        else:
            if proc.poll() is not None:
                stop = "programs exited"
    finally:
        if proc.poll() is None:  # Only this run's own process tree, by its id.
            subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            proc.wait()

    df, uz, con = read(df_log), read(uz_log), read(console)
    print("stopped:", stop)
    for line in con.splitlines():
        if any(k in line for k in FATAL) or line.startswith(("DDTRAVEL", "DDTOWN active", "DDTCONV")):
            print("console", line[:190])
    for label, text in (("uz", uz), ("df", df)):
        for line in text.splitlines():
            if "travel" in line or "error" in line or "stale" in line or "resumed" in line:
                print(label, line[:220])
    converted = sorted(p.name for p in cache.iterdir())
    reached = re.search(r"travel: Doom reached pixel (\d+),(\d+)(?:, ([\d.]+) s after)?", df)
    pulled = "did not arrive after fast travel" in df
    status = [l for l in df.splitlines() if "sync engaged" in l]
    after = [l for l in status if reached and df.find(l) > reached.start()]
    df_pixel = re.search(r"pixel=(\d+),(\d+)", after[-1]) if after else None
    uz_travel = re.search(r"travel: Daggerfall placed the player at world [\d.]+,[\d.]+ yaw [\d.-]+ pixel (\d+),(\d+)", uz)
    want = tuple(dest.split(","))
    print("check: towns converted during the run:", ", ".join(converted) or "nothing")
    print("check: Daggerfall followed Doom's old position:", pulled)
    print("check: Doom reached:", reached.group(0) if reached else "not seen")
    print("check: Daggerfall's pixel after Doom arrived:", df_pixel.group(0) if df_pixel else "no status line after arrival")
    seconds = float(reached.group(3)) if reached and reached.group(3) else None
    ok = bool(reached and not pulled and df_pixel and df_pixel.groups() == reached.groups()[:2] and reached.groups()[:2] == want
              and uz_travel and uz_travel.groups() == want)
    print("check: arrival took", f"{seconds:.1f} s" if seconds is not None else "unknown", "(over 30 s needed to test the old limit)")
    print("result:", "PASS" if ok and seconds is not None and seconds > 30 else "PASS (arrival under 30 s, the old limit was not tested)" if ok else "FAIL")


if __name__ == "__main__":
    main()
