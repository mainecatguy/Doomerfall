"""Stock Doom check for the netevents card: DOOM.WAD E1M1 with no bridge, stock and with the DRLA set, through
quiet_run with -stdout. Prints whether E1M1 loaded and counts of fatal, script error and unknown-class lines.

usage: e1m1.py <uzdoom.exe> <scratch folder>
"""
import subprocess
import sys
from pathlib import Path

QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD"
MODS = Path(r"D:\dev\DoomDaggerfall\GameMods")
DRLA = [MODS / n for n in ("DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3")]
BG = ["+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0"]

exe, scratch = sys.argv[1], Path(sys.argv[2])
scratch.mkdir(parents=True, exist_ok=True)
for name, files in (("stock", []), ("drla", DRLA)):
    args = [exe, "-iwad", IWAD] + (["-file", *map(str, files)] if files else []) + ["-config", str(scratch / f"{name}.ini"), "-skill", "3", "+map", "E1M1", "-stdout"] + BG + ["+wait 140;quit"]
    out = subprocess.run([sys.executable, QUIET, "--timeout", "40", "--cwd", str(scratch), "--", *args], stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace").stdout
    (scratch / f"{name}.out").write_text(out)
    lines = out.splitlines()
    count = lambda *keys: sum(any(k in l for k in keys) for l in lines)
    print(f"== {name}: reached E1M1 {'E1M1 - Hangar' in out}, fatal {count('FATAL', 'aborted', 'past end of stream')}, "
          f"script errors {count('Script error')}, unknown {count('Unknown')}, local events {count('DDLOCALEVENTS')}")
