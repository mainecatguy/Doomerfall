"""Sweeps the outdoor torch (dd_torch_range x dd_torch_outdoor_intensity) on a tilted night view and prints
each Doom frame's torch pool (row profile minus the torch-off frame) next to Daggerfall Unity's.

The torch-on and torch-off reference runs come from night.py (defaults: the wilderness pair "wp" / "wp0", see
work/notes/20261203-225857.md; "tp" / "tp0" for the town):
  night.py run wp  --wild --wild-at=-400,-6600 --pitch 35 --steps "22:0 22:0"
  night.py run wp0 --wild --wild-at=-400,-6600 --pitch 35 --steps "22:0 22:0" --torch-scale 0.0

usage: wild_sweep.py [--on wp] [--off wp0] [--town | --at X,Y] [--pitch 35] [--prefix s] [--norun] REACH:INTENSITY ...
"""
import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = Path(r"D:\dev\DoomDaggerfall-loop\review\lightparity-night\run")
sys.path.insert(0, str(HERE))
import rows  # noqa: E402


def last(folder):
    shots = sorted(folder.glob("*.png"), key=lambda p: p.stat().st_mtime)
    return rows.profile(str(shots[-1])) if shots else None


def line(label, vals):
    print(" ".join(f"{v:6.1f}" for v in vals), " ", label)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--on", default="wp")
    ap.add_argument("--off", default="wp0")
    ap.add_argument("--town", action="store_true", help="level town view (no harness, so no pitch)")
    ap.add_argument("--at", default="-400,-6600", help="harness move from the town start (0,0 = tilted town view)")
    ap.add_argument("--pitch", default="35")
    ap.add_argument("--prefix", default="s")
    ap.add_argument("--norun", action="store_true", help="only print the profiles of earlier runs")
    ap.add_argument("pairs", nargs="*")
    a = ap.parse_args()
    for p in a.pairs:
        reach, inten = p.split(":")
        name = f"{a.prefix}{reach}_{inten}"
        if not a.norun:
            where = [] if a.town else ["--wild", f"--wild-at={a.at}"]
            subprocess.run([sys.executable, str(HERE / "night.py"), "run", name] + where +
                           ["--pitch", a.pitch, "--steps", "22:0 22:0", "--doom-args",
                            "+dd_torch_range", reach, "+dd_torch_outdoor_intensity", inten],
                           stdout=subprocess.DEVNULL, check=False)
    dfon = rows.profile(str(sorted((RUNS / f"{a.on}-dfshots").glob("step*.png"))[-1]))
    dfoff = rows.profile(str(sorted((RUNS / f"{a.off}-dfshots").glob("step*.png"))[-1]))
    uzoff = last(RUNS / f"{a.off}-shots")
    print("torch pool (torch on minus torch off), rows 50%..95%, 5% bands")
    line("Daggerfall Unity", [x - y for x, y in zip(dfon, dfoff)])
    for name, ref in ((a.on, None),) + tuple((f"{a.prefix}{p.replace(':', '_')}", p) for p in a.pairs):
        v = last(RUNS / f"{name}-shots")
        if v:
            d = [x - y for x, y in zip(v, uzoff)]
            err = sum(abs(x - y - (s - t)) for x, y, s, t in zip(v, uzoff, dfon, dfoff)) / len(v)
            line(f"Doom {ref or 'default'} (mean abs diff {err:.1f})", d)


if __name__ == "__main__":
    main()
