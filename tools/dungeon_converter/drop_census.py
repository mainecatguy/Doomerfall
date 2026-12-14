"""Route drops a player body does not fall off, over a set of dungeons (DropCensus.cs; work/notes/20261214-104327.md).

Usage: python drop_census.py <DungeonConverter.dll> <out dir outside the repo> [set file, default fidelity_set.txt]
Prints one DROPCENSUS line per dungeon and the totals.
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
dll, out = sys.argv[1], sys.argv[2]
ids = [m[1] for l in open(sys.argv[3] if len(sys.argv) > 3 else os.path.join(HERE, "fidelity_set.txt"))
       if (m := re.match(r"#?(\d+)\s", l))]  # "#<map id>\t<label>"; comment lines start with "# "
tot = [0] * 5
for mid in ids:
    r = subprocess.run(["dotnet", dll, "#" + mid, "--out", out, "--drop-census"], capture_output=True, text=True)
    line = next((l for l in r.stdout.splitlines() if l.startswith("DROPCENSUS")), f"DROPCENSUS #{mid} failed exit {r.returncode}")
    print(mid, line, flush=True)
    m = re.search(r"drops (\d+) held_at_node (\d+) not_straight_on (\d+) no_fall_within_48 (\d+)", line)
    if m:
        tot[0] += 1
        for i in range(4):
            tot[i + 1] += int(m[i + 1])
print(f"TOTAL dungeons {tot[0]} drops {tot[1]} held_at_node {tot[2]} not_straight_on {tot[3]} no_fall_within_48 {tot[4]}")
