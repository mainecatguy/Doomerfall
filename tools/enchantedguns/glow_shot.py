"""Enchanted floor gun glow (test only), without Daggerfall: DOOM.WAD E1M1 with play_drlax.bat's DRLA set, doomerfall.pk3
and the harness glow_shot.zs, which puts DRLA shotgun pickups on the floor, some carrying the DoomerfallGunEnchant0 token
that a gun dropped from Daggerfall's inventory carries.

  shot  <uzdoom.exe> <out>          a plain gun (left) and an enchanted gun (right); screenshots in <out>/shots
  perf  <uzdoom.exe> <out> [count]  frames per second with no guns, <count> plain guns, <count> enchanted guns (64)
  --nodrla                          stock DOOM.WAD and doomerfall.pk3 only

Wrap it in quiet_run.py. Screenshots show game art, so keep them out of the repository.
"""
import subprocess
import sys
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
IWAD = Path(r"D:\dev\DoomDaggerfall\GameResources\wads\DOOM.WAD")
MODS = Path(r"D:\dev\DoomDaggerfall\GameMods")
DRLA = ["DoomRL_Arsenal_1.1.5.pk3", "DoomRL_Monsters_Beta_7.3.pk3", "drlax_1.2b.pk3"]


def main():
    mode, exe, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]).resolve()
    count = sys.argv[4] if len(sys.argv) > 4 and sys.argv[4].isdigit() else "64"
    out.mkdir(parents=True, exist_ok=True)
    shots = out / "shots"
    shots.mkdir(exist_ok=True)
    if mode == "shot":  # perf takes no screenshots and leaves the last shot run's pictures
        for old in shots.glob("*.png"):
            old.unlink()
    mod = out / "doomerfall.pk3"
    subprocess.run([sys.executable, str(REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(mod)], check=True, stdout=subprocess.DEVNULL)
    harness = out / "glowshot.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.write(HERE / "glow_shot.zs", "zscript.txt")
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "GlowShot" }\n')
        z.writestr("cvarinfo.txt", "server int dd_glowshot = 0;\nserver int dd_glowcount = 64;\n")
    cfg = out / f"{mode}.cfg"
    cfg.write_text("wait 70; screenshot; wait 30; screenshot; wait 5; quit\n" if mode == "shot" else "wait 900; quit\n")
    drla = [] if "--nodrla" in sys.argv else [str(MODS / n) for n in DRLA]  # stock Doom: the pickup is "Shotgun"
    args = [str(exe), "-iwad", str(IWAD), "-file", *drla, str(mod), str(harness),
            "-config", str(out / f"{mode}.ini"), "-stdout", "-skill", "3", "-nomonsters", "-nosound", "-noactivate",
            "-width", "1280", "-height", "720", "+vid_fullscreen", "0", "+wipetype", "0",
            "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0",
            "+screenshot_type", "png", "+screenshot_dir", str(shots), "+vid_vsync", "0", "+cl_capfps", "1" if mode == "shot" else "0",
            "+gl_lights", "1", "+r_drawplayersprites", "0", "+screenblocks", "11", "+show_messages", "0",
            "+set", "dd_glowshot", "1" if mode == "shot" else "2", "+set", "dd_glowcount", count,
            "+map", "E1M1", "+exec", str(cfg)]
    log = out / f"{mode}.out"
    with open(log, "wb") as f:
        p = subprocess.Popen(args, cwd=out, stdout=f, stderr=subprocess.STDOUT)
        deadline = time.monotonic() + 60
        while p.poll() is None and time.monotonic() < deadline:
            time.sleep(0.2)
            if "GLOWSHOT done" in log.read_text(errors="replace"):
                time.sleep(0.5)
                break
        if p.poll() is None:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)
            p.wait()
    text = log.read_text(errors="replace")
    for line in text.splitlines():
        if line.startswith("GLOWSHOT") or "dfg enchanted glow" in line or "rror" in line:
            print(line)
    print(f"{len(list(shots.glob('*.png')))} screenshots in {shots}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
