"""Leftover fractional magicka is saved: paired run (both real games, quiet_run's private desktop, private config).
Daggerfall runs -dfmagickasavetest (DoomerfallMagickaSaveTest.cs): spends a fractional crowd-spell cost, saves, loads,
and compares the fraction and the pool; then loads a save with the value removed (an old save).

usage: magicka_save.py <play folder holding doomerfall-launcher.exe, uzdoom/, dfu/>
Prints the test's lines and ALL OK or NOT OK.
"""
import subprocess
import sys
import time
from pathlib import Path

QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD"
DAGGER = r"D:\dev\DoomDaggerfall\GameResources\DAGGER"
FATAL = ("Fatal error", "FATAL", "VM execution aborted", "Unhandled exception")
TIMEOUT = 90


def read(path):
    return path.read_text(errors="replace") if path.exists() else ""


def main():
    play = Path(sys.argv[1])
    run = play.parent / "results" / "magicka-save"
    run.mkdir(parents=True, exist_ok=True)
    uz_log, df_log, console = run / "uz.log", run / "df.log", run / "log-console.txt"
    for path in (uz_log, df_log, console, run / "launcher.log"):
        path.unlink(missing_ok=True)
    uz_args = ["-config", str(run / "uzdoom.ini"), "-dfbridgelog", str(uz_log), "-noautoload", "-skill", "3", "+logfile", str(console),
               "+map", "E1M1", "+vid_fullscreen", "0", "+wipetype", "0",
               "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0"]
    dfu_args = ["-dfbridgelog", str(df_log), "-dfsynctest", DAGGER, "-dfmagickasavetest",
                "-screen-fullscreen", "0", "-screen-width", "1280", "-screen-height", "800"]
    command = [sys.executable, QUIET, "--timeout", str(TIMEOUT), "--", str(play / "doomerfall-launcher.exe"), "--minimized", "--nodraw",
               "--uzdoom", str(play / "uzdoom" / "uzdoom.exe"), "--dfu", str(play / "dfu" / "DaggerfallUnity.exe"), "--iwad", IWAD,
               "--uzdoom-cwd", str(run), "--log", str(run / "launcher.log")]
    command += ["--mod", str(play.parent / "doomerfall.pk3")]   # the mod's folder zipped (src/ as the pk3 root)
    for arg in uz_args:
        command += ["--uzdoom-arg", arg]
    for arg in dfu_args:
        command += ["--dfu-arg", arg]
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    deadline = time.time() + TIMEOUT + 5
    while time.time() < deadline and proc.poll() is None:
        if any(k in read(console) for k in FATAL):
            print("FATAL in console log")
            break
        if "magicka save test: finished" in read(df_log):
            time.sleep(1.0)
            break
        time.sleep(0.3)
    proc.wait()
    df = read(df_log)
    for line in df.splitlines():
        if "magicka save test" in line or "error" in line.lower():
            print(line)
    fails = df.count("magicka save test: FAIL")
    print(f"{df.count('magicka save test: PASS')} passed, {fails} failed")
    print("ALL OK" if "magicka save test: finished" in df and fails == 0 else "NOT OK")


if __name__ == "__main__":
    main()
