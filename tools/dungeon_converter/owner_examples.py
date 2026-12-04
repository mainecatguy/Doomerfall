"""The owner's two exact-shape examples as a test (owner_examples/zscript.zs): walk off high ledges and ramps into the
open area below, and ride each vertical lift up and step onto the ledge beside its top.

Usage (whole script under quiet_run.py, as AGENTS.md says):
  python quiet_run.py --timeout 300 -- python tools/dungeon_converter/owner_examples.py <dir> <slug> [--exe uzdoom.exe]
<dir> holds <slug>.wad from --exact-shape and the _mesh/_doors/_player packages from --export-mesh (same dir).
Prints the OE lines; exit 0 only if the run finished with no failures.
"""
import os
import re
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
model = None  # --model <DungeonConverter.dll> "<dungeon name>": check drop-wall edges against Daggerfall's model
if "--model" in args:
    model = args[args.index("--model") + 1:args.index("--model") + 3]; del args[args.index("--model"):args.index("--model") + 3]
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
        # With --model the ZScript's own drop verdict (every edge blocked at every height counts) is only Doom's half;
        # the model-checked line below decides, so show it as information instead of a second, contradicting verdict.
        if model and line.startswith(("OE drop PASS", "OE drop FAIL")):
            line = "OE drop-doom INFO (Doom side only, decided by the model-checked line below)" + line[len("OE drop FAIL"):]
        if model and line.startswith("OEDONE"):
            line += " (drop counted Doom side only; see the model-checked line)"
        print(line)
if any(l.startswith("FTDONE") for l in lines): sys.exit(0)
done = [l for l in lines if l.startswith("OEDONE")]
print(f"finished={bool(done)} after {time.time() - started:.0f} s")
ok = bool(done) and "failed 0" in done[0]
# --model <DungeonConverter.dll> "<dungeon>": check each drop-wall edge against Daggerfall's model. The candidates look
# 40 units across the line for the open area, so a real wall between (Scourg Barrow y -3451.5: model 72007's wall face
# 960..1056, then 9 units of solid) is picked too, and so is a line inside a walkway that ends at a wall a few units on.
# Along the body's whole way across (2 to 23 units past the line: the probe counts as across when its centre is a
# radius past it, so its front edge goes about two radii past) the model must have air from the top's step height to a
# body above it. Where it has none at any of those points, Daggerfall blocks as well (drop-closed).
# Also across the body's width (its centre line and 10 units to each side; the player's radius is 10.5): a diagonal
# line ending at a wall (Scourg Barrow line 19489) puts the wall in the box's way but not in its centre line's.
STEPS = [2 + 3 * i for i in range(8)]
SIDES = [-10, 0, 10]
if model and done:
    walls = [re.match(r"OE drop-wall line (\d+) at (\S+),(\S+) top (\S+) towards (\S+),(\S+):", l) for l in lines]
    walls = [w for w in walls if w]
    pts = []
    for w in walls:
        x, y, dx, dy = (float(w.group(i)) for i in (2, 3, 5, 6))
        pts += [f"{x + dx * d - dy * s:.2f},{y + dy * d + dx * s:.2f}" for d in STEPS for s in SIDES]
    cols = {}
    if pts:
        r = subprocess.run(["dotnet", model[0], model[1], "--out", mapdir, "--exact-shape",
                            "--exact-measure", "columns:" + ";".join(pts)], capture_output=True, text=True)
        for l in r.stdout.splitlines():
            p = l.split()
            if p[:1] == ["COL"]:
                cols[(round(float(p[1]), 1), round(float(p[2]), 1))] = [tuple(map(float, s.split(":"))) for s in p[3:]]
    # A drop also needs a fall in Daggerfall: at the farthest points the model's air must reach 48 below the top (as the
    # test asks of Doom). Where its floor carries on at the top's height (Scourg Barrow line 4284, a walkway at 1344
    # going on under a ceiling at 1416; line 15193, the floor at 192 going on), the edge is no drop there (drop-flat).
    real = flat = 0
    for k, w in enumerate(walls):
        top = float(w.group(4))
        opened, falls = [], []
        n = len(STEPS) * len(SIDES)
        for j, p in enumerate(pts[n * k:n * (k + 1)]):
            x, y = (round(float(v), 1) for v in p.split(","))
            room = [(lo, hi) for lo, hi in cols.get((x, y), []) if lo <= top + 24 and hi >= top + 56]
            opened.append(bool(room))
            if j >= n - len(SIDES): falls.append(any(lo <= top - 48 for lo, hi in room))
        if all(opened) and not all(falls):
            flat += 1
            print(f"OE drop-flat line {w.group(1)} at {w.group(2)},{w.group(3)} top {top:.0f}: Daggerfall's floor carries on, no drop")
        elif all(opened):
            real += 1
            print(f"OE drop-wall-real line {w.group(1)} at {w.group(2)},{w.group(3)} top {top:.0f}: Daggerfall has room across the line")
    closed = len(walls) - real - flat
    print(f"OE drop-closed INFO {closed} of {len(walls)} blocked edges have a wall or solid in the body's way across the line in Daggerfall's model too")
    drop_ok = real == 0 and any(l.startswith("OE drop-walk") and not l.startswith("OE drop-walk INFO 0 ") for l in lines)
    lifts_ok = not any(l.startswith("OE lift") and "FAIL" in l for l in lines)
    print(f"OE drop (model-checked) {'PASS' if drop_ok else 'FAIL'}: {real} edges blocked in Doom where Daggerfall has room")
    ok = drop_ok and lifts_ok
sys.exit(0 if ok else 1)
