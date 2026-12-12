"""facing 01: stock DOOM.WAD E1M1 starts and runs, with and without the DRLA set, on a given uzdoom.exe.

usage: e1m1_check.py <uzdoom.exe> <out dir>
Prints per variant: quiet_run exit code, whether a fatal error or a DDFACE line appeared (there must be none on E1M1).
"""
import subprocess
import sys
from pathlib import Path

QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD"
MODS = Path(r"D:\dev\DoomDaggerfall\GameMods")
DRLA = [str(MODS / n) for n in ("DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3")]
FATAL = ("FATAL", "VM execution aborted", "Execution could not continue", "Unhandled exception")

exe, out = sys.argv[1], Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
for name, files in (("stock", []), ("drla", DRLA)):
    log = out / f"log-{name}.txt"
    log.unlink(missing_ok=True)
    args = [exe, "-noactivate", "-iwad", IWAD, "-nosound", "-noautoload"] + (["-file", *files] if files else []) + [
            "-config", str(out / f"{name}.ini"), "-skill", "3", "+logfile", name, "+i_pauseinbackground", "0",
            "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+vid_fullscreen", "0", "+map", "E1M1", "+wait 140;quit"]
    code = subprocess.call([sys.executable, QUIET, "--timeout", "40", "--cwd", str(out), "--", *args],
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    logs = [p for p in out.glob(f"*{name}*.txt")]
    body = "".join(p.read_text(errors="replace") for p in logs)
    fatal = [k for k in FATAL if k in body]
    print(f"{name}: exit {code}, logs {[p.name for p in logs]} ({len(body)} bytes), E1M1 entered {'E1M1' in body}, "
          f"fatal {fatal or 'none'}, DDFACE lines {body.count('DDFACE')}")
code = subprocess.call([sys.executable, QUIET, "--timeout", "30", "--cwd", str(out), "--", exe, "-iwad", IWAD, "-norun", "-nosound", "-stdout"],
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
print(f"-norun startup check exit {code} (1337 is success)")
