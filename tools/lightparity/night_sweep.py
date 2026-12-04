"""Sweeps the torch reach (dd_torch_range; the old dd_torch_outdoor_reach is gone) at night in the town (night.py runs, one step at 22:00) and prints the row profile
of each Doom frame next to Daggerfall Unity's (rows.py).

usage: night_sweep.py [REACH ...]   (default 0.5 0.65 0.8 1; "off" runs with the torch off)
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = Path(r"D:\dev\DoomDaggerfall-loop\review\lightparity-night\run")
sys.path.insert(0, str(HERE))
import rows  # noqa: E402


def main():
    reaches = sys.argv[1:] or ["0.5", "0.65", "0.8", "1"]
    for r in reaches:
        args = ["+dd_torch", "0"] if r == "off" else ["+dd_torch_range", r]
        subprocess.run([sys.executable, str(HERE / "night.py"), "run", f"r{r}", "--steps", "22:0", "--doom-args"] + args,
                       stdout=subprocess.DEVNULL, check=False)
    print("rows from 50% to 100% of the height, 5% each")
    df = sorted((RUNS / f"r{reaches[0]}-dfshots").glob("step*.png"))
    if df:
        print(" ".join(f"{v:5.1f}" for v in rows.profile(str(df[-1]))), "  Daggerfall Unity")
    for r in reaches:
        shots = sorted((RUNS / f"r{r}-shots").glob("*.png"), key=lambda p: p.stat().st_mtime)
        if shots:
            print(" ".join(f"{v:5.1f}" for v in rows.profile(str(shots[-1]))), f"  Doom {r}", shots[-1].name)


if __name__ == "__main__":
    main()
