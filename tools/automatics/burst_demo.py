"""Demo of the Automatics burst reset (burstreset 01): DOOM.WAD E1M1 with play_drlax.bat's DRLA set, doomerfall.pk3, the
harness burst_demo.zs, and a fake Daggerfall peer sending Automatics 25's burst rule (+30% on the first 3 shots of a
burst). The player gets the stock Chaingun and DRLA's Battle Rifle, with damage numbers on and targets ahead.

  play   python tools/automatics/burst_demo.py play <uzdoom.exe> <bridge.dll> <out>
         a normal window; shoot by hand. The peer runs until the game is closed. Uses <out>/doomerfall.pk3 if it is
         there, else builds it.
  smoke  python quiet_run.py --timeout 150 -- python tools/automatics/burst_demo.py smoke <uzdoom.exe> <bridge.dll> <out>
         starts the demo hidden and checks that the rules arrived and the harness and mod loaded without errors.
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


def main():
    mode, exe, dll, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    mod = out / "doomerfall.pk3"
    if not mod.exists():  # a review demo folder ships its doomerfall.pk3 prebuilt
        subprocess.run([sys.executable, str(at.REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(mod)], check=True)
    harness = out / "burstdemo.pk3"
    with zipfile.ZipFile(harness, "w") as z:
        z.write(HERE / "burst_demo.zs", "zscript.txt")
        z.writestr("mapinfo.txt", 'gameinfo { addeventhandlers = "BurstDemo" }\n')
    args = [str(exe), "-iwad", str(at.IWAD), "-file", *map(str, [at.MODS / n for n in at.DRLA] + [mod, harness]),
            "-config", str(out / f"{mode}.ini"), "-stdout", "-skill", "3", "-nomonsters", "+set", "dd_ruletest", "1",
            "+set", "dd_damagenumbers", "1", "+vid_fullscreen", "0"]
    if mode == "smoke":
        args += ["-nosound", "-noactivate", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
                 "+vid_lowerinbackground", "0"]
    peer = at.Peer(dll)
    peer.sheet("burst")
    args += ["-dfbridge", peer.id, "+map", "E1M1"]
    log = out / f"{mode}.out"
    try:
        with open(log, "wb") as f:
            p = subprocess.Popen(args, cwd=out, stdout=f, stderr=subprocess.STDOUT)
            deadline = time.monotonic() + (90 if mode == "smoke" else 24 * 3600)
            while p.poll() is None and time.monotonic() < deadline:
                peer.pump()
                time.sleep(0.004)
                if mode == "smoke" and "BURSTDEMO ready" in log.read_text(errors="replace"):
                    time.sleep(3)  # a few seconds of play with the rules loaded
                    break
            if p.poll() is None:
                p.kill()
                p.wait()
    finally:
        peer.close()
    if mode != "smoke":
        return 0
    text = log.read_text(errors="replace")
    bad = [l for l in text.splitlines() if at.BAD.search(l) or re.search(r'Script error, "burstdemo\.pk3', l)]
    ok = "BURSTDEMO ready" in text and not bad
    print("smoke", "PASS" if ok else "FAIL", bad[:5], [l for l in text.splitlines() if "BURSTDEMO" in l][-3:])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
