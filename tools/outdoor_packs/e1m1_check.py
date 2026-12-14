"""DOOM.WAD E1M1 checks for an engine build: stock and with the DRLA set, then -norun (exit 1337 is success).

Usage: e1m1_check.py EXE OUTDIR
"""
import re, subprocess, sys
from pathlib import Path

QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
GAME = Path(r"D:\dev\DoomDaggerfall\GameResources")
MODS = Path(r"D:\dev\DoomDaggerfall\GameMods")
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
FATAL = ("DIED WITH FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map")

uz, out = sys.argv[1], Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
for label, mods in (("stock", []), ("drla", [str(MODS / n) for n in DRLA])):
    log = out / f"check-{label}.txt"
    log.unlink(missing_ok=True)
    args = ["-iwad", str(GAME / "wads" / "DOOM.WAD"), "-config", str(out / f"check-{label}.ini"), "+map", "E1M1", "+logfile", str(log),
            "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0"] + (["-file"] + mods if mods else [])
    r = subprocess.run([sys.executable, QUIET, "--timeout", "35", "--cwd", str(out), "--", uz, "-stdout"] + args,
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace")
    body = r.stdout + r.stderr + (log.read_text(errors="replace") if log.exists() else "")
    errors = len(re.findall(r"Script error|ZScript error|VM execution aborted", body))
    print(label, "exit", r.returncode, "script errors", errors, "E1M1 loaded", "E1M1" in body, "fatal", any(k in body for k in FATAL))
    for line in body.splitlines():
        if re.search(r"Script error|ZScript error|VM execution aborted", line):
            print("   ", line[:200])
code = subprocess.call([sys.executable, QUIET, "--timeout", "25", "--", uz, "-iwad", str(GAME / "wads" / "DOOM.WAD"), "-norun", "-nosound",
                        "-config", str(out / "check-norun.ini")])
print("norun exit", code)
