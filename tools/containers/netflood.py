"""Shows the old pile path's failure without Daggerfall (2026-12-05): one frame writes N pile-sized network events,
as the old dd_items.cpp did when a paused Doom resumed with whole pile lists queued. Stock DOOM.WAD E1M1, no bridge.

usage: netflood.py UZDOOM_EXE RUN_DIR [COUNT]
"""
import subprocess
import sys
from pathlib import Path

exe, runs = Path(sys.argv[1]), Path(sys.argv[2])
count = int(sys.argv[3]) if len(sys.argv) > 3 else 300
runs.mkdir(parents=True, exist_ok=True)
row = "netevent dfi_item:7:%016x:205:3:4:1234.000:-2345.000:64.000:24.000:18.000\n"
(runs / "flood.cfg").write_text("".join(row % i for i in range(count)))
log = runs / "log-flood.txt"
log.unlink(missing_ok=True)
code = subprocess.call([sys.executable, r"D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py", "--timeout", "30", "--cwd", str(runs), "--",
                        str(exe), "-iwad", r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD", "-config", str(runs / "flood.ini"), "-noautoload",
                        "+logfile", "flood", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0",
                        "+vid_fullscreen", "0", "+map", "E1M1", "+wait 70;exec flood.cfg;wait 70;quit"],
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
body = log.read_text(errors="replace") if log.exists() else ""
print("events", count, "bytes about", count * len(row), "exit", code, "| fatal:", next((l for l in body.splitlines() if "past end" in l or "FATAL" in l), "none"))
