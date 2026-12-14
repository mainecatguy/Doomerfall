"""The converter's face debug (DD_EXACT_DEBUG_AT) at points, saved to a file, with the lines near a box printed.

Usage: python debug_at.py <DungeonConverter.dll> <dungeon> <work dir> "x,y[;x,y]" [x0,y0,x1,y1]
Prints every "debug at" line, and "near" edges with both ends inside the optional box.
"""
import os
import re
import subprocess
import sys

dll, name, work, at = sys.argv[1:5]
box = [float(v) for v in sys.argv[5].split(",")] if len(sys.argv) > 5 else None
os.makedirs(work, exist_ok=True)
res = subprocess.run(["dotnet", dll, name, "--out", work, "--exact-shape"], capture_output=True, text=True,
                     env=dict(os.environ, DD_EXACT_DEBUG_AT=at))
open(os.path.join(work, "debug.txt"), "w").write(res.stdout)
for l in res.stdout.splitlines():
    if l.startswith("debug at") and " area -" in l: continue  # the outer face
    if l.startswith("debug at") or (l.startswith("debug   ") and "->" in l and "near" not in l): print(l[:300])
    elif box and "edge" in l and "near" in l:
        m = re.search(r"edge ([-\d.]+),([-\d.]+) -> ([-\d.]+),([-\d.]+)", l)
        x0, y0, x1, y1 = map(float, m.groups())
        if all(box[0] <= x <= box[2] for x in (x0, x1)) and all(box[1] <= y <= box[3] for y in (y0, y1)): print(l[:300])
