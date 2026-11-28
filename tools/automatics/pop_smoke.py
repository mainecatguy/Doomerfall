"""DOOM.WAD E1M1 smoke check for the Automatics slow-band pop (automaticspop 01): the map loads and runs, stock and with
play_drlax.bat's DRLA set, with doomerfall.pk3 and no Daggerfall session, while the player fires a chaingun (the pop
itself needs Daggerfall's Automatics 50 rules, so none appears here; bands_test.py checks that).

usage: python quiet_run.py --timeout 200 -- python tools/automatics/pop_smoke.py <uzdoom.exe> <work folder>
"""
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import automatics_test as at  # noqa: E402

BAD = re.compile(r'Script error, "doomerfall\.pk3|doomerfall\.pk3:zscript\S*, line \d+|\bFatal error|VM execution aborted', re.I)


def run(exe, work, name, files):
    out = work / f"{name}.out"
    # Fire the pistol a few times so bullets land, then report how many pops exist and quit.
    args = [str(exe), "-iwad", str(at.IWAD), "-file", *map(str, files), "-config", str(work / f"{name}.ini"), "-nosound",
            "-noautoload", "-noactivate", "-stdout", "+i_pauseinbackground", "0", "+vid_activeinbackground", "1",
            "+vid_lowerinbackground", "0", "+vid_fullscreen", "0", "-width", "320", "-height", "200", "-skill", "3",
            "+map", "E1M1", "+wait 105", "+give chaingun", "+wait 35", "+use chaingun", "+wait 70", "+attack", "+wait 140",
            "-attack", "+wait 35", "+echo SMOKE alive", "+wait 10", "+quit"]
    with open(out, "wb") as f:
        p = subprocess.Popen(args, cwd=work, stdout=f, stderr=subprocess.STDOUT)
        try:
            p.wait(timeout=60)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
    text = out.read_text(errors="replace")
    return p.returncode, text


def main():
    exe, work = Path(sys.argv[1]), Path(sys.argv[2])
    work.mkdir(parents=True, exist_ok=True)
    mod = work / "doomerfall.pk3"
    subprocess.run([sys.executable, str(at.REPO / "scripts" / "doomerfall" / "build_pk3.py"), str(mod)], check=True)
    ok = True
    for name, files in (("stock", [mod]), ("drla", [at.MODS / n for n in at.DRLA] + [mod])):
        t0 = time.monotonic()
        rc, text = run(exe, work, name, files)
        alive = "SMOKE alive" in text
        bad = [l for l in text.splitlines() if BAD.search(l)]
        print(f"{'PASS' if alive and not bad else 'FAIL'} {name}: exit {rc}, reached the end {alive}, doomerfall errors {bad[:3]}, "
              f"{time.monotonic() - t0:.1f} s", flush=True)
        ok &= alive and not bad
    print("RESULT", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
