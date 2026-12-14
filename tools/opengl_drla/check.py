"""Starts UZDoom on a chosen render backend with the DRLA set loaded and checks that it reaches a level and keeps running.

Usage (always through quiet_run, which hides the window):
  python D:\\dev\\DoomDaggerfall\\scripts\\overnight\\quiet_run.py --timeout 60 -- python tools/opengl_drla/check.py
      --exe UZDOOM.EXE --out DIR [--backend 0] [--extra PK3 ...] [--map E1M1] [--seconds 20]

--backend is vid_preferbackend: 0 OpenGL, 1 Vulkan, 2 OpenGL ES. It is written into a private config in --out, because
the backend is chosen before command-line cvars run. --extra adds pk3s after DRLA (for example doomerfall.pk3 and
doomerfall-drla.pk3). The game runs --seconds after the map starts (the map's actors tick and the DRLA HUD draws),
then is killed. PASS needs: the backend's startup line, the map loaded, no crash, and the process still alive at the end.
Writes stdout.txt in --out and prints PASS or FAIL with the reason.
"""
import argparse
import pathlib
import subprocess
import sys
import threading
import time

MODS = pathlib.Path(r"D:\dev\DoomDaggerfall\GameMods")
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]
BACKEND_LINE = {0: "GL_VENDOR", 1: "Vulkan device", 2: "GL_VENDOR"}

ap = argparse.ArgumentParser()
ap.add_argument("--exe", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--iwad", default=r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD")
ap.add_argument("--backend", type=int, default=0)
ap.add_argument("--extra", nargs="*", default=[])
ap.add_argument("--nodrla", action="store_true")
ap.add_argument("--plain", action="store_true", help="leave out the player graphics settings")
ap.add_argument("--map", default="E1M1")
ap.add_argument("--seconds", type=float, default=20)
ap.add_argument("--timeout", type=float, default=60)
a = ap.parse_args()

out = pathlib.Path(a.out)
out.mkdir(parents=True, exist_ok=True)
ini = out / "check.ini"
ini.write_text(f"[GlobalSettings]\nvid_preferbackend={a.backend}\n", encoding="ascii")
files = ([] if a.nodrla else [str(MODS / f) for f in DRLA]) + a.extra
cmd = [a.exe, "-iwad", a.iwad, *(["-file", *files] if files else []), "-config", str(ini), "-skill", "3",
       "+map", a.map, "-stdout", "-nosound", "-noactivate",
       "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0", "+vid_fullscreen", "0"]
if not a.plain:  # The graphics settings players get (architecture.md, Graphics), as quiet_run adds them to uzdoom.exe.
    cmd += ["+gl_bloom", "1", "+gl_light_shadowmap", "1", "+gl_ssao", "2", "+gl_lens", "1"]
proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", cwd=str(out))
lines = []
reader = threading.Thread(target=lambda: lines.extend(proc.stdout), daemon=True)
reader.start()

start = time.time()
map_at = None
while time.time() - start < a.timeout and proc.poll() is None:
    if map_at is None and any(l.strip().upper().startswith(a.map.upper() + " - ") for l in list(lines)):
        map_at = time.time()
    if map_at is not None and time.time() - map_at >= a.seconds:
        break
    time.sleep(0.5)
alive = proc.poll() is None
if alive:
    proc.kill()
proc.wait()
reader.join(5)
text = "".join(lines)
(out / "stdout.txt").write_text(text, encoding="utf-8")

why = []
if BACKEND_LINE[a.backend] not in text:
    why.append(f"no '{BACKEND_LINE[a.backend]}' line (backend {a.backend} did not start)")
if map_at is None:
    why.append(f"{a.map} never started")
if not alive:
    why.append(f"process exited early with code {proc.returncode}")
for bad in ("Unhandled exception", "Execution could not continue", "access violation", "VM execution aborted"):
    if bad.lower() in text.lower():
        why.append(f"log has '{bad}'")
renderer = [l.strip() for l in text.splitlines() if "GL_RENDERER" in l or "GL_VERSION" in l or "Vulkan device" in l]
print("\n".join(renderer))
print(("PASS" if not why else "FAIL: " + "; ".join(why)) + f"  (log: {out / 'stdout.txt'})")
sys.exit(1 if why else 0)
