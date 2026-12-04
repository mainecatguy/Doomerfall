"""DOOM.WAD E1M1 without a bridge, stock and with DRLA, on a given UZDoom build and doomerfall.pk3: the changes must
stay inactive there. usage: e1m1_check.py UZDOOM_EXE DOOMERFALL_PK3"""
import subprocess
import sys
from pathlib import Path

QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = GAME.parent / "GameMods"
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map")

exe, pk3 = sys.argv[1], sys.argv[2]
runs = Path(r"D:\dev\DoomDaggerfall-build\monster-attention") / "check"
runs.mkdir(parents=True, exist_ok=True)
for label, mods in (("stock", []), ("drla", [str(MODS / n) for n in DRLA])):
    log = runs / f"check-{label}.log"
    log.unlink(missing_ok=True)
    (runs / f"log-check-{label}-log.txt").unlink(missing_ok=True)
    command = [sys.executable, QUIET, "--timeout", "30", "--cwd", str(runs), "--", exe, "-iwad", str(GAME / "wads" / "DOOM.WAD"),
               "-config", str(runs / f"check-{label}.ini"), "-noautoload", "-skill", "3", "-file", *mods, pk3, "+logfile", log.name,
               "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+vid_fullscreen", "0",
               "+map", "E1M1", "+wait 140;quit"]
    code = subprocess.call(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    found = log if log.exists() else runs / f"log-check-{label}-log.txt"   # quiet_run may rename the log
    body = found.read_text(errors="replace") if found.exists() else ""
    errors = [l for l in body.splitlines() if "Script error" in l]
    print(label, "exit", code, "| script errors", len(errors), "| doomerfall script errors", sum("doomerfall" in l.lower() for l in errors),
          "| fatal", any(k in body for k in FATAL), "| E1M1 reached", "E1M1" in body)
