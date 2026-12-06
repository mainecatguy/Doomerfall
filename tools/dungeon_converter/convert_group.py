"""Converts one location group as the game's town cache does (--group <id> --ddt <file>), timed, for comparing shapes.

usage: convert_group.py <converter.exe> <group> <out dir> [--grid] [--keep-wad] [--extra args...]
Exact shape is the default; --grid sets DD_GRID_SHAPE=1 as play-grid.bat does. Prints the run time and the size of
the .ddt entry, and leaves the converter's output in <out dir>/log.txt.
"""
import os
import subprocess
import sys
import time
from pathlib import Path

ARENA2 = r"D:\dev\DoomDaggerfall\GameResources\DAGGER\ARENA2"


def main():
    exe, group, out = sys.argv[1], int(sys.argv[2]), Path(sys.argv[3])
    rest = sys.argv[4:]
    grid, keep = "--grid" in rest, "--keep-wad" in rest  # --keep-wad: no runtime entry, so the map WADs stay on disk
    rest = [a for a in rest if a not in ("--grid", "--keep-wad")]
    out.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, DD_GRID_SHAPE="1" if grid else "0")
    env.pop("DD_EXACT_SHAPE", None)
    ddt = out / f"T{group:05d}{'' if grid else 'X'}.ddt"
    start = time.time()
    with open(out / "log.txt", "w") as log:
        code = subprocess.call([exe, "--group", str(group), *([] if keep else ["--ddt", str(ddt)]), "--out", str(out), "--arena2", ARENA2, *rest],
                               stdout=log, stderr=subprocess.STDOUT, env=env)
    seconds = time.time() - start
    size = ddt.stat().st_size if ddt.exists() else -1
    print(f"CONVERT group {group} {'grid' if grid else 'exact'} exit {code} seconds {seconds:.1f} ddt {size}")
    for line in open(out / "log.txt", errors="replace"):
        if any(k in line for k in ("EXACT", "split:", "seam", "weld:", "rror")):
            print("  " + line.rstrip())
    return code


if __name__ == "__main__":
    sys.exit(main())
