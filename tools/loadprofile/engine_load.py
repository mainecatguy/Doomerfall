"""UZDoom's side of a load: one converted location from the cache, timed by log line (work/notes/20261128-092351.md).

Usage: engine_load.py --kit KIT --ddt FILE --group GROUP --out DIR [--repeat 3]
KIT is a staged play folder (uzdoom\\, data\\ddruntime.pk3, data\\overworld.pk3). FILE is a converted location, such as
profile_convert.py's <case>/out.ddt. Starts UZDoom alone (no Daggerfall) through quiet_run.py on that map, with
+developer 3, and stamps each line of its output as it arrives. Prints when the level banner,
the cache, the node build, the mesh and the texture precache lines appear, relative to the level banner.
"""
import argparse
import queue
import threading
import shutil
import subprocess
import sys
import time
from pathlib import Path

QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
KEYS = ("DDLOADTIME", "DDTCACHE", "DDTCONV", "BSP generation", "MD5 =", "caching nodes", "Starting all scripts", "DFDOORS spawned",
        "DFACTIONS loaded", "DDMON", "DDTM place", "DDTOWN", "DDNATURE", "DFMesh", "DDHORIZON", "Textures precached",
        "DDENC spawned", "DDENC timing", "DDWEATHER exterior", "script parsing")


def map_name(group):
    if group < 1000000:
        return f"DDT{group:05d}"
    digits, v, c = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ", group - 1000000, []
    for _ in range(5):
        c.append(digits[v % 36])
        v //= 36
    return "DDS" + "".join(reversed(c))


def run(args, n):
    run_dir = args.out / f"run{n}"
    shutil.rmtree(run_dir, ignore_errors=True)
    (run_dir / "cache").mkdir(parents=True)
    shutil.copy2(args.ddt, run_dir / "cache" / f"T{args.group:05d}.ddt")
    log = run_dir / "console.txt"
    mapname = map_name(args.group)
    uz = [str(args.uzdoom or args.kit / "uzdoom" / "uzdoom.exe"), "-iwad", str(GAME / "wads" / "DOOM2.WAD"), "-file", str(args.kit / "data" / "ddruntime.pk3"),
          str(args.kit / "data" / "overworld.pk3"), "-config", str(run_dir / "uz.ini"), "-ddtowncache", str(run_dir / "cache"),
          "-ddconverter", str(run_dir / "no-converter.exe"), "-ddarena2", str(GAME / "DAGGER" / "ARENA2"), "-noautoload", "-skill", "3",
          "+developer", "3", "+vid_fullscreen", "0", "+wipetype", "0", "+i_pauseinbackground", "0",
          "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0"] + args.uz_flag + ["+map", mapname]
    proc = subprocess.Popen([sys.executable, QUIET, "--timeout", str(args.timeout), "--"] + uz, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, errors="replace", bufsize=1, cwd=run_dir)  # a CrashReport.zip lands in run_dir
    t0, stamps, done_at, line = time.perf_counter(), [], None, ""
    lines = queue.Queue()
    threading.Thread(target=lambda: [lines.put(l) for l in proc.stdout] + [lines.put(None)], daemon=True).start()
    while time.perf_counter() - t0 < args.timeout + 2:
        try:
            line = lines.get(timeout=0.05)
        except queue.Empty:
            line = ""
        if line is None:
            break
        if line:
            stamps.append(((time.perf_counter() - t0) * 1000, line.rstrip()))
        if done_at is None and any("Textures precached" in l for _, l in stamps[-3:]):
            done_at = time.perf_counter()
        if done_at and time.perf_counter() - done_at > 3:
            break
    if line is None:  # output closed: give a crash handler time to write CrashReport.zip before stopping anything
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            pass
    ended = proc.poll()
    print(f"  UZDoom {'still running, stopped' if ended is None else f'exited with code {ended}'} at {(time.perf_counter() - t0):.1f} s")
    if proc.poll() is None:
        subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        proc.wait()
    (run_dir / "stamped.txt").write_text("".join(f"{t:9.1f} {l}\n" for t, l in stamps))
    banner = next((t for t, l in stamps if mapname in l.upper() or "\x1d" in l), None)
    rows = [(t, l) for t, l in stamps if any(k in l for k in KEYS) or l.upper().startswith(mapname)]
    return banner, rows, any("FATAL" in l or "Execution could not continue" in l for _, l in stamps)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kit", type=Path, required=True)
    ap.add_argument("--ddt", type=Path, required=True)
    ap.add_argument("--group", type=int, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--repeat", type=int, default=3)
    ap.add_argument("--uzdoom", type=Path, help="another uzdoom.exe, such as a private build with symbols")
    ap.add_argument("--uz-flag", action="append", default=[], help="one more UZDoom argument (repeatable), such as +dd_loadtiming")
    ap.add_argument("--timeout", type=int, default=40, help="seconds before quiet_run.py stops UZDoom")
    args = ap.parse_args()
    for n in range(args.repeat):
        banner, rows, fatal = run(args, n)
        print(f"\nrun {n}: {'FATAL ' if fatal else ''}times in ms after UZDoom started (log polled; the level banner is the map's start)")
        for t, l in rows:
            print(f"  {t:8.0f}  {l[:150]}")
        if fatal:
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
