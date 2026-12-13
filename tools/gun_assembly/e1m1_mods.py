"""Stock DOOM.WAD E1M1 with the DRLA set and the Doomerfall PK3s from the assembled review folder, no Daggerfall: the
new DoomerfallGunAssembly handler must load and stay quiet. About 30 s through quiet_run with a private config.

usage: python e1m1_mods.py
"""
import re
import subprocess
import sys
from pathlib import Path

REVIEW = Path(r"D:\dev\DoomDaggerfall-loop\review\bugfixb9-assembly")
QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
MODS = Path(r"D:\dev\DoomDaggerfall\GameMods")
out = REVIEW / "e1m1"
out.mkdir(parents=True, exist_ok=True)
files = [str(MODS / n) for n in ("DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3")]
files += [str(REVIEW / n) for n in ("doomerfall.pk3", "doomerfall-drla.pk3")]
cmd = [sys.executable, QUIET, "--timeout", "30", "--cwd", str(out), "--", str(REVIEW / "uzdoom" / "uzdoom.exe"),
       "-iwad", r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD", "-config", str(out / "mods.ini"), "-noautoload",
       "-file", *files, "+map", "E1M1", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
       "+vid_lowerinbackground", "0", "+vid_fullscreen", "0", "-stdout"]
log = out / "mods.out"
with open(log, "w") as f:
    code = subprocess.call(cmd, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT)
t = log.read_text(errors="replace")
errors = re.findall(r"Script error, \"([^\"]+)\"", t)
print(f"exit {code}; script errors in: {errors}; fatal {bool(re.search(r'Fatal error|DIED WITH FATAL', t))}; "
      f"assembly reports {t.count('dfg assembled')}; E1M1 reached {'E1M1' in t}")
