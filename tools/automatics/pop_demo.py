"""Demo of the Automatics slow-band pop (automaticspop 01): DOOM.WAD E1M1 with play_drlax.bat's DRLA set, doomerfall.pk3,
the harness pop_demo.zs, and a fake Daggerfall peer sending the Automatics 50 rules. The player gets DRLA's Battle
Rifle (slow band); two targets stand in front.

  record  python quiet_run.py --timeout 200 -- python tools/automatics/pop_demo.py record <uzdoom.exe> <bridge.dll> <out>
          fires at the targets, then at a wall, taking a screenshot every tic; writes <out>/pop.gif (real time) and
          <out>/pop-slow.gif (quarter speed). Screenshots show game art, so keep them out of the repository.
  play    python tools/automatics/pop_demo.py play <uzdoom.exe> <bridge.dll> <out>
          a normal window; shoot by hand. The peer runs until the game is closed. Uses <out>/doomerfall.pk3 if it is
          there, else builds it.
"""
import re
import subprocess
import sys
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import automatics_test as at  # noqa: E402

at.RULES["bands"] = {195: 25, 196: 1, 197: 7, 198: 1, 199: 1000}  # skill 50's band rules, as bands_test.py
FRAMES = 110


def main():
    mode, exe, dll, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    shots = out / "shots"
    shots.mkdir(exist_ok=True)
    for old in shots.glob("*.png"):
        old.unlink()
    mod = out / "doomerfall.pk3"
    if mode == "record" or not mod.exists():  # a review demo folder ships its doomerfall.pk3 prebuilt
        subprocess.run([sys.executable, str(at.REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(mod)], check=True)
    harness = out / "popdemo.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.write(HERE / "pop_demo.zs", "zscript.txt")
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "PopDemo" }\n')
        z.writestr("cvarinfo.txt", "server int dd_popdemo = 0;\n")
    args = [str(exe), "-iwad", str(at.IWAD), "-file", *map(str, [at.MODS / n for n in at.DRLA] + [mod, harness]),
            "-config", str(out / f"{mode}.ini"), "-stdout", "-skill", "3", "-nomonsters", "+set", "dd_ruletest", "1",
            "+set", "dd_popdemo", "1" if mode == "record" else "2", "+vid_fullscreen", "0"]
    if mode == "record":
        cfg = out / "shots.cfg"
        cfg.write_text("wait 120; " + "; ".join(["screenshot", "wait 1"] * FRAMES) + "; wait 10; quit\n")
        args += ["-nosound", "-noactivate", "-width", "1280", "-height", "720", "+wipetype", "0",
                 "+i_pauseinbackground", "0", "+vid_activeinbackground", "1", "+vid_lowerinbackground", "0",
                 "+vid_scalemode", "5", "+vid_scale_customwidth", "640", "+vid_scale_customheight", "360",
                 "+screenshot_type", "png", "+screenshot_dir", str(shots), "+vid_vsync", "0", "+cl_capfps", "0",
                 "+r_drawplayersprites", "0", "+screenblocks", "12", "+show_messages", "0", "+con_notifytime", "0"]
    peer = at.Peer(dll)
    peer.sheet("bands")
    args += ["-dfbridge", peer.id, "+map", "E1M1"]
    if mode == "record":
        args += ["+exec", str(out / "shots.cfg")]
    log = out / f"{mode}.out"
    try:
        with open(log, "wb") as f:
            p = subprocess.Popen(args, cwd=out, stdout=f, stderr=subprocess.STDOUT)
            deadline = time.monotonic() + (90 if mode == "record" else 24 * 3600)
            while p.poll() is None and time.monotonic() < deadline:
                peer.pump()
                time.sleep(0.004)
            if p.poll() is None:
                p.kill()
                p.wait()
    finally:
        peer.close()
    if mode != "record":
        return 0
    text = log.read_text(errors="replace")
    print("\n".join(l for l in text.splitlines() if l.startswith("POPDEMO") and "waiting" not in l)[-2000:])
    pngs = sorted(shots.glob("*.png"))
    print(f"{len(pngs)} screenshots")
    if not pngs:
        return 1
    from PIL import Image
    frames = [Image.open(x).convert("RGB").resize((640, 360)) for x in pngs]
    for name, ms in (("pop.gif", 29), ("pop-slow.gif", 114)):
        frames[0].save(out / name, save_all=True, append_images=frames[1:], duration=ms, loop=0)
        print(f"wrote {out / name}")
    return 0 if re.search(r"POPDEMO fired, [1-9]\d* pops", text) else 1


if __name__ == "__main__":
    sys.exit(main())
