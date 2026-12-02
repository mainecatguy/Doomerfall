"""Loads Doom E2M1..E2M9 with DRLA Arsenal + DRLAX many times and logs the loose loot.

usage: python run.py <outdir> <loads per map>
The log (outdir/survey.log) is read by analyze.py.
"""
import os
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = r"D:\dev\DoomDaggerfall"
EXE = r"D:\dev\DoomDaggerfall-build\uzdoom\Release\uzdoom.exe"
out = os.path.abspath(sys.argv[1])
loads = int(sys.argv[2])
os.makedirs(out, exist_ok=True)
pk3 = os.path.join(out, "lootsurvey.pk3")
with zipfile.ZipFile(pk3, "w") as z:
    for n in os.listdir(os.path.join(HERE, "mod")):
        z.write(os.path.join(HERE, "mod", n), n)
# "wait" only delays the rest of its own command string, so the loads are chained aliases.
maps = [f"e2m{m}" for _ in range(loads) for m in range(1, 10)]
with open(os.path.join(out, "survey.cfg"), "w") as f:
    for i, name in enumerate(maps):
        print(f'alias ls{i} "map {name}; wait 240; ls{i + 1}"', file=f)
    print(f'alias ls{len(maps)} quit', file=f)
    print('wait 5; i_timescale 8; ls0', file=f)  # aliases exist only once startup has finished
log = os.path.join(out, "survey.log")
timeout = 60 + len(maps) * 4
with open(log, "wb") as logfile:
    subprocess.run([
    sys.executable, ROOT + r"\scripts\overnight\quiet_run.py", "--timeout", str(timeout), "--cwd", out, "--",
    EXE, "-config", os.path.join(out, "survey.ini"), "-iwad", ROOT + r"\GameResources\wads\DOOM.WAD",
    "-file", ROOT + r"\GameMods\DoomRL_Arsenal_1.1.5.pk3", ROOT + r"\GameMods\drlax_1.2b.pk3", pk3,
    "-nomonsters", "-stdout", "+set", "i_pauseinbackground", "0", "+set", "vid_activeinbackground", "1",
    "+set", "vid_lowerinbackground", "0", "+set", "skill", "3", "+set", "i_timescale", "8", "+set", "playerclass", "Marine",
    "+exec", "survey.cfg"], stdout=logfile, stderr=subprocess.STDOUT)
