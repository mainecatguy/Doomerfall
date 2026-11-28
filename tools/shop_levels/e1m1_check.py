"""E1M1 regression check for an engine change: stock DOOM.WAD and with the DRLA set, each about 5 seconds of play.

    python tools/shop_levels/e1m1_check.py UZDOOM_EXE OUT_DIR
"""
import re
import subprocess
import sys
from pathlib import Path

QUIET = r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py"
WAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD"
MODS = Path(r"D:\dev\DoomDaggerfall\GameMods")
DRLA = [str(MODS / n) for n in ("DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3")]
FATAL = ("FATAL", "VM execution aborted", "Execution could not continue", "Unable to open map")

exe, out = sys.argv[1], Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
ok = True
for name, files in (("stock", []), ("drla", DRLA)):
    log = out / f"log-{name}.txt"   # UZDoom writes +logfile NAME to log-NAME.txt in its working folder
    log.unlink(missing_ok=True)
    ini = out / f"{name}.ini"
    if not ini.exists():   # OpenGL: Vulkan cannot make a device on quiet_run's private desktop
        ini.write_text("[GlobalSettings]\nvid_preferbackend=1\n")
    args = [sys.executable, QUIET, "--timeout", "45", "--cwd", str(out), "--", exe, "-iwad", WAD] + (["-file"] + files if files else []) + [
        "-config", str(out / f"{name}.ini"), "-skill", "3", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
        "+vid_lowerinbackground", "0", "+vid_fullscreen", "0", "+logfile", name, "+map", "E1M1", "+wait 175;quit"]
    code = subprocess.call(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    body = log.read_text(errors="replace") if log.exists() else ""
    bad = [l for l in body.splitlines() if any(k in l for k in FATAL)]
    entered = bool(re.search(r"E1M1", body))
    print(f"{name}: exit {code}, log {len(body.splitlines())} lines, E1M1 {'entered' if entered else 'NOT seen'}, fatal lines {len(bad)}")
    for l in bad[:5]:
        print("   ", l)
    ok = ok and entered and not bad
print("E1M1 check:", "PASS" if ok else "FAIL")
