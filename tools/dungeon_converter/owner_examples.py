"""The owner's two exact-shape examples as a test (owner_examples/zscript.zs): walk off high ledges and ramps into the
open area below, and ride each vertical lift up and step onto the ledge beside its top.

Usage (whole script under quiet_run.py, as AGENTS.md says):
  python quiet_run.py --timeout 300 -- python tools/dungeon_converter/owner_examples.py <dir> <slug> [--exe uzdoom.exe]
<dir> holds <slug>.wad from --exact-shape and the _mesh/_doors/_player packages from --export-mesh (same dir).
Prints the OE lines; exit 0 only if the run finished with no failures.
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
EXE = r"D:\dev\DoomDaggerfall-build\uzdoom-mesh\Release\uzdoom.exe"
IWAD = r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM2.WAD"

args = sys.argv[1:]
if "--exe" in args:
    EXE = args[args.index("--exe") + 1]; del args[args.index("--exe"):args.index("--exe") + 2]
script = "owner_examples"  # --script frame_time: run frame_time/zscript.zs instead (frame time, FT lines)
if "--script" in args:
    script = args[args.index("--script") + 1]; del args[args.index("--script"):args.index("--script") + 2]
packages = None  # --packages <dir>: take _mesh/_doors/_player from another conversion (to test an older map)
if "--packages" in args:
    packages = args[args.index("--packages") + 1]; del args[args.index("--packages"):args.index("--packages") + 2]
if "--log-dir" in args:  # write the log and config somewhere else (a read-only evidence folder)
    logdir = args[args.index("--log-dir") + 1]; del args[args.index("--log-dir"):args.index("--log-dir") + 2]
else:
    logdir = None
folder, slug = os.path.abspath(args[0]), args[1]
mapdir, folder = folder, os.path.abspath(logdir or folder)
os.makedirs(folder, exist_ok=True)
log = os.path.join(folder, "owner_examples.log")
if os.path.exists(log):
    os.remove(log)
config = os.path.join(folder, "owner_examples.ini")
with open(config, "w", newline="\n") as f:
    f.write("[GlobalSettings]\nqueryiwad=false\nvid_fullscreen=false\nwin_maximized=false\n")
files = [os.path.join(mapdir, slug + ".wad")] + [os.path.join(packages or mapdir, slug + s) for s in ("_mesh.pk3", "_doors.pk3", "_player.pk3")]
files = [p for p in files if os.path.exists(p)]
out = open(os.path.join(folder, "owner_examples.stdout"), "w")
proc = subprocess.Popen([EXE, "-iwad", IWAD, "-file", *files, os.path.join(HERE, script), "-config", config,
                         "-noactivate", "-nosound", "-nomonsters", "-skill", "3", "-stdout", "+vid_fullscreen", "0",
                         "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0",
                         "+logfile", "owner_examples.log", "+map", "MAP01"], cwd=folder, stdout=out, stderr=subprocess.STDOUT)
started = time.time()
try:
    limit = 240 if script == "owner_examples" else 60
    while time.time() - started < limit and proc.poll() is None:
        time.sleep(0.5)
        if os.path.exists(log):
            text = open(log, errors="replace").read() + open(out.name, errors="replace").read()
            if "OEDONE" in text or "FTDONE" in text or "Script error" in text or "FatalError" in text:
                break
finally:
    if proc.poll() is None:
        proc.kill()
    proc.wait()
out.close()
lines = open(log if os.path.exists(log) else out.name, errors="replace").read().splitlines()
for line in lines:
    if line.startswith(("OE ", "OEDONE", "FT ", "FTDONE")) or "error" in line.lower():
        print(line)
if any(l.startswith("FTDONE") for l in lines): sys.exit(0)
done = [l for l in lines if l.startswith("OEDONE")]
print(f"finished={bool(done)} after {time.time() - started:.0f} s")
sys.exit(0 if done and "failed 0" in done[0] else 1)
