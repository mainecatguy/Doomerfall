"""Stock-Doom check for this lane's UZDoom (test only): DOOM.WAD E1M1 alone and with the DRLA set from play_drlax.bat,
each for a short run on a private desktop with a private config. Prints each log's errors and the map it reached.

usage: e1m1_check.py <uzdoom.exe> <scratch folder>
"""
import subprocess
import sys
from pathlib import Path

QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
MODS = Path(r"D:\dev\DoomDaggerfall\GameMods")
IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD"
DRLA = [MODS / n for n in ("DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3")]
BG = ["+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0"]

exe, scratch = sys.argv[1], Path(sys.argv[2])
scratch.mkdir(parents=True, exist_ok=True)
for name, files in (("stock", []), ("drla", DRLA)):
    log = scratch / f"e1m1-{name}.log"
    log.unlink(missing_ok=True)
    args = [exe, "-iwad", IWAD] + (["-file", *map(str, files)] if files else []) + ["-config", str(scratch / f"e1m1-{name}.ini"), "-skill", "3", "+map", "E1M1", "+logfile", str(log)] + BG
    subprocess.run([sys.executable, QUIET, "--timeout", "25", "--cwd", str(scratch), "--", *args], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
    text = log.read_text(errors="replace") if log.exists() else ""
    bad = [l for l in text.splitlines() if any(k in l.lower() for k in ("error", "fatal", "aborted", "exception"))]
    print(f"== {name}: {len(text.splitlines())} log lines, reached E1M1: {'E1M1' in text}, error lines: {len(bad)}")
    for l in bad[:10]:
        print("   ", l)
