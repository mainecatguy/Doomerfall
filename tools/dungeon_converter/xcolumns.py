"""Daggerfall model columns (air intervals) at several points: --exact-measure column:x,y, once per point.

usage: xcolumns.py <DungeonConverter.dll> <dungeon> <out dir> "x,y" ["x,y" ...]
"""
import subprocess
import sys

dll, name, out = sys.argv[1:4]
for c in sys.argv[4:]:
    r = subprocess.run(["dotnet", dll, name, "--out", out, "--exact-shape", "--exact-measure", "column:" + c],
                       capture_output=True, text=True)
    print(f"column {c}: " + "; ".join(l.strip() for l in r.stdout.splitlines() if l.startswith(("air", "solid", "  air"))))
