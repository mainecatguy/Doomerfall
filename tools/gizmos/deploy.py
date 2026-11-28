"""Gizmo kit deploy check (gizmos 01): DOOM.WAD E1M1 with DRLA, DRLA X, doomerfall.pk3 and doomerfall-drla.pk3 (no bridge).
usage: deploy.py [STAGE]   STAGE holds uzdoom/, doomerfall.pk3 and doomerfall-drla.pk3 (default review/gizmos).
Each kit touched by the player must place its anchor and raise its DRLA X machine; a spent anchor raises a husk; a
destroyed anchor takes its machine. Logs go to STAGE/test-gizmos."""
import subprocess
import sys
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = Path(r"D:\dev\DoomDaggerfall")
STAGE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"D:\dev\DoomDaggerfall-loop\review\gizmos")
OUT = STAGE / "test-gizmos"
OUT.mkdir(parents=True, exist_ok=True)
harness = OUT / "harness.pk3"
with zipfile.ZipFile(harness, "w") as z:
    z.writestr("zscript.txt", (HERE / "deploy.zs").read_text())
    z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "GZHarness" }\n')
log = OUT / "log-deploy-log.txt"  # what +logfile deploy.log writes here
log.unlink(missing_ok=True)
mods = [G / "GameMods" / n for n in ("DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3")]
cmd = [sys.executable, str(G / "scripts/overnight/quiet_run.py"), "--timeout", "40", "--cwd", str(OUT), "--",
       str(STAGE / "uzdoom/uzdoom.exe"), "-iwad", str(G / "GameResources/wads/DOOM.WAD"), "-config", str(OUT / "deploy.ini"),
       "-noautoload", "-skill", "3", "-file", *map(str, mods), str(STAGE / "doomerfall.pk3"), str(STAGE / "doomerfall-drla.pk3"),
       str(harness), "+logfile", "deploy.log", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
       "+vid_lowerinbackground", "0", "+vid_fullscreen", "0", "+map", "E1M1"]
proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
end = time.time() + 40
while time.time() < end and proc.poll() is None and "GZDONE" not in (log.read_text(errors="replace") if log.exists() else ""):
    time.sleep(0.25)
if proc.poll() is None:
    subprocess.call(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
body = log.read_text(errors="replace") if log.exists() else ""
for line in body.splitlines():
    if line.startswith("GZ") or "You set down" in line or ("Script error" in line and "doomerfall" in line.lower()):
        print(line[:200])
if "GZRESULT" not in body:
    print("no result; log:", log)
