"""DOOM.WAD E1M1 with no Daggerfall session, stock and with play_drlax.bat's DRLA set: no script errors.

usage: python tools/rifles/plain_doom.py <play folder>   (doomerfall.pk3 and uzdoom/ as rifle_perks.py leaves them)
"""
import re
import subprocess
import sys
from pathlib import Path

QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD"
MODS = Path(r"D:\dev\DoomDaggerfall\GameMods")
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
BAD = re.compile(r'Script error, "doomerfall|doomerfall\.pk3:zscript\S*, line \d+|\bFatal error|VM execution aborted', re.I)

play = Path(sys.argv[1]).resolve()
ok = True
for name, mods in (("stock", []), ("drla", [str(MODS / f) for f in DRLA])):
    command = [sys.executable, QUIET, "--timeout", "25", "--cwd", str(play), "--", str(play / "uzdoom" / "uzdoom.exe"),
               "-iwad", IWAD, "-file", *mods, str(play / "doomerfall.pk3"), "-config", str(play / f"plain-{name}.ini"),
               "-noautoload", "-nosound", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
               "+vid_lowerinbackground", "0", "+vid_fullscreen", "0", "+logfile", f"plain-{name}", "+map", "E1M1"]
    code = subprocess.run(command, capture_output=True).returncode
    log = play / f"log-plain-{name}.txt"
    text = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
    errors = [l for l in text.splitlines() if BAD.search(l)]
    good = bool(text) and "E1M1" in text and not errors and "rifles:" not in text
    ok &= good
    print(name, "PASS" if good else "FAIL", "exit", code, "lines", len(text.splitlines()), errors[:3])
sys.exit(0 if ok else 1)
