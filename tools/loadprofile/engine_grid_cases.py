"""Engine load of both test dungeons at every grid (work/notes/20261128-092351.md).

Usage: engine_grid_cases.py --root D:\\dev\\DoomDaggerfall-build\\loadprofile --kit KIT
Needs <root>/r1/dungeon_630439035/out.ddt and <root>/r3 from profile_convert.py (runtime and :cell8/:quad cases).
Builds finer-grid cache files with swap_mapwad.py and runs engine_load.py on each; logs in <root>/eng-<id>-<grid>.
"""
import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KEYS = ("FATAL", "DDS", "MD5", "nodes", "BSP", "type 4", "type 1", "DFDOORS", "DFACTIONS", "DDMON", "DDENC spawned", "DFMesh")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--kit", required=True)
    args = ap.parse_args()
    r = args.root
    base = {"701948302": (r / "r3" / "dungeon_701948302" / "out.ddt", 30450958, "DDSHJ8I6"),
            "630439035": (r / "r1" / "dungeon_630439035" / "out.ddt", 30244859, "DDSHETH7")}
    cases = [("701948302", "cell12"), ("630439035", "cell12")] + [(d, v) for d in base for v in ("cell8", "quad")]
    (r / "eng-ddt").mkdir(exist_ok=True)
    for d, v in cases:
        ddt, group, name = base[d]
        if v != "cell12":
            out = r / "eng-ddt" / f"{d}_{v}.ddt"
            subprocess.run([sys.executable, str(HERE / "swap_mapwad.py"), str(ddt), str(r / "r3" / f"dungeon_{d}_{v}" / f"{d}.wad"), name, str(out)], check=True)
            ddt = out
        print(f"=== {d} {v}")
        p = subprocess.run([sys.executable, str(HERE / "engine_load.py"), "--kit", args.kit, "--ddt", str(ddt), "--group", str(group),
                            "--out", str(r / f"eng-{d}-{v}"), "--repeat", "1"], capture_output=True, text=True, errors="replace")
        for line in p.stdout.splitlines():
            if any(k in line for k in KEYS):
                print(line[:120])
    return 0


if __name__ == "__main__":
    sys.exit(main())
