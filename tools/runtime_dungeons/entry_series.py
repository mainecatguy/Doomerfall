"""Repeated paired dungeon entries, as recorded in work/notes/20261203-192039.md: maps holding two dungeon locations
(every door in one session), single dungeons, and a runtime conversion. Logs go to --out; one summary file per series.

Usage: entry_series.py --stage <installed play folder with data/> --out <dir> [--repeat N]
"""
import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERIES = [("chain", ["--timeout", "120", "--each-dungeon", "--chain", "6715", "9132", "8563"]),
          ("single", ["--timeout", "90", "9183", "7154", "3", "4"]),
          ("runtime", ["--timeout", "120", "312:runtime"])]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--repeat", type=int, default=5)
    args = ap.parse_args()
    s = args.stage
    common = ["--uzdoom", str(s / "uzdoom" / "uzdoom.exe"), "--kit", str(s), "--data", str(s / "data"),
              "--converter", str(s / "data" / "converter" / "DungeonConverter.exe"), "--out", str(args.out)]
    args.out.mkdir(parents=True, exist_ok=True)
    failed = 0
    for name, extra in SERIES:
        repeat = ["--repeat", str(args.repeat if name != "runtime" else min(args.repeat, 2))]
        with open(args.out / f"series-{name}.txt", "w") as log:
            code = subprocess.call([sys.executable, str(HERE / "run_entries.py")] + common + repeat + extra, stdout=log, stderr=subprocess.STDOUT)
        print(f"{name}: exit {code}")
        failed += code != 0
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
