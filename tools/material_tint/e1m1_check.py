"""Stock E1M1 checks for a material tint build (materialtint 07): plain DOOM.WAD, then with the DRLA set from
play_drlax.bat, each about 25 s through quiet_run with a private config, plus the -norun startup check (exit 1337).
Reports exit codes, tint log lines, script errors and fatal errors.

usage: python e1m1_check.py UZDOOM_EXE OUTDIR
"""
import re
import subprocess
import sys
from pathlib import Path

QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD"
MODS = Path(r"D:\dev\DoomDaggerfall\GameMods")
DRLA = [str(MODS / n) for n in ("DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3")]
BG = ["+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+vid_fullscreen", "0"]

exe, out = sys.argv[1], Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)


def run(name, args, timeout):
    log = out / f"{name}.out"
    cmd = [sys.executable, QUIET, "--timeout", str(timeout), "--cwd", str(out), "--", exe, "-iwad", IWAD, "-config", str(out / f"{name}.ini"), *args, "-stdout"]
    with open(log, "w") as f:
        code = subprocess.call(cmd, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT)
    t = log.read_text(errors="replace")
    tint = len(re.findall(r"tint", t, re.I))
    errs = len(re.findall(r"Script error", t))
    fatal = bool(re.search(r"Fatal error|Very Fatal Error", t, re.I))	# not class names such as Midas_Statue_Fatality
    print(f"{name}: exit {code}, tint lines {tint}, script errors {errs}, fatal {fatal}")


run("norun", ["-norun", "-nosound"], 60)
run("stock", ["-noautoload", "+map", "E1M1", *BG], 25)
run("drla", ["-noautoload", "-file", *DRLA, "+map", "E1M1", *BG], 30)
