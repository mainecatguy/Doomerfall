"""In-engine tint timing on one worker, pinned to idle cores (materialtint 05/06).

usage: python time_run.py UZDOOM_EXE REFDIR LOG [--cpus 12,14] [--runs N] [--cache DIR]

--cache (materialtint 07): the tint cache folder (-ddtintcache); an empty folder gives the cold, uncached times.
The first material of each gun includes preparing its frames; the other materials only colour.

Prints per-core load first (typeperf, 3 s), then runs `uzdoom.exe -ddtinttest REFDIR` through quiet_run, started with
`cmd /c start /affinity` so the whole process (game thread and the one tint worker) runs only on the given logical
CPUs, at high priority. Two CPUs on different physical cores: the worker gets one to itself while the game thread,
which only waits for the set, has the other. Prints the DDTINT lines of each run.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]


def load():
    out = subprocess.run(["typeperf", r"\Processor(*)\% Processor Time", "-sc", "3", "-si", "1"], capture_output=True, text=True).stdout
    rows = [l for l in out.splitlines() if l.startswith('"') and "/" in l[:6]]
    head = [l for l in out.splitlines() if l.startswith('"(PDH')]
    if not rows or not head:
        print("typeperf: no data"); return
    names = [h.split("Processor(")[-1].split(")")[0] for h in head[0].split('","')[1:]]
    vals = [[float(v.strip('"') or 0) for v in r.split('","')[1:]] for r in rows]
    avg = [sum(c) / len(c) for c in zip(*vals)]
    print("load %:", " ".join(f"{n}={a:.0f}" for n, a in zip(names, avg)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("exe"); ap.add_argument("ref"); ap.add_argument("log")
    ap.add_argument("--cpus", default="12,14"); ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--timeout", type=int, default=300); ap.add_argument("--cache", default="")
    a = ap.parse_args()
    mask = sum(1 << int(c) for c in a.cpus.split(",") if c)
    log = Path(a.log).resolve()
    log.parent.mkdir(parents=True, exist_ok=True)
    for run in range(a.runs):
        load()
        lf = log.with_name(f"{log.stem}-{run}{log.suffix}")
        lf.unlink(missing_ok=True)
        pin = ["cmd", "/c", "start", "/b", "/wait", "/high", "/affinity", f"{mask:X}"] if mask else []
        cmd = [sys.executable, QUIET, "--timeout", str(a.timeout), "--cwd", str(lf.parent), "--", *pin, a.exe, "-noactivate", "-nosound", "-iwad", str(GAME / "wads" / "DOOM.WAD"),
               "-config", str(lf.parent / "time_run.ini"), "-noautoload", "-file", *[str(MODS / n) for n in DRLA],
               "-ddtinttest", a.ref, *(["-ddtintcache", a.cache] if a.cache else []), "+logfile", str(lf), "+vid_fullscreen", "0",
               "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+map", "E1M1"]
        with open(lf.with_suffix(".out"), "w") as so:
            code = subprocess.call(cmd + ["-stdout"], stdin=subprocess.DEVNULL, stdout=so, stderr=subprocess.STDOUT)
        print(f"run {run} exit {code}")
        out = lf.with_suffix(".out")
        if not out.exists(): continue
        per, verdict = {}, {}
        for l in out.read_text(errors="replace").splitlines():
            m = re.match(r"DDTINT (\S+) (\S+): .*worker ([\d.]+) ms.*: (\S+)$", l.strip())
            if m:
                per.setdefault(m[1], []).append(float(m[3])); verdict.setdefault(m[1], set()).add(m[4])
            elif l.startswith("DDTINT") and ("PASS" in l or "FAIL" in l): print(" ", l.strip())
        for g, t in per.items():
            print(f"  {g}: {len(t)} materials, per material {min(t):.0f}-{max(t):.0f} ms, all {sum(t):.0f} ms, {'/'.join(sorted(verdict[g]))}; in order: {' '.join(f'{x:.0f}' for x in t)}")


if __name__ == "__main__":
    main()
