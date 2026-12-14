"""One example per place (64-unit square) of a dungeon_air.py class, across dungeons (test tool).

Usage: python air_examples.py <parity out dir> <class prefix> [limit]
"""
import os
import sys

out, prefix = sys.argv[1], sys.argv[2]
limit = int(sys.argv[3]) if len(sys.argv) > 3 else 30
shown = 0
for slug in sorted(os.listdir(out)):
    path = os.path.join(out, slug, "air", "samples.txt")
    if not os.path.exists(path): continue
    seen = {}
    for row in open(path):
        p = row.rstrip("\n").split("\t")
        if len(p) < 6 or not p[0].startswith(prefix): continue
        key = (int(float(p[1]) // 64), int(float(p[2]) // 64), int(float(p[3]) // 64))
        seen[key] = seen.get(key, 0) + 1
        if seen[key] > 1: continue
        if shown < limit: print(f"{slug}\t{p[0]}\t{p[1]},{p[2]} f{p[3]}\t{p[4]}\t{p[5]}")
        shown += 1
print(f"{shown} places")
