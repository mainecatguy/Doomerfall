"""facing 01: summarizes the DDFACE lines of paired dungeon runs (tools/runtime_dungeons/run_entries.py --out DIR).

usage: facing_report.py <runs dir>
Per run folder: monsters facing a doorway, monsters on the random fallback (and how many of those had doors in reach that
a wall hid), and that every doorway facing lies within the +-30 degree spread of its door's bearing. A monster can be
logged twice when a revisit or a claim spawns it again; each id counts once.
"""
import re
import sys
from pathlib import Path

DOOR = re.compile(r"DDFACE ([0-9a-f]+) door (-?\d+),(-?\d+) dist (\d+) spread (-?\d+) yaw (-?[\d.]+)")
RANDOM = re.compile(r"DDFACE ([0-9a-f]+) random yaw (-?[\d.]+) \((\d+) doors near, none clear\)")

total_door = total_random = 0
for run in sorted(p for p in Path(sys.argv[1]).iterdir() if p.is_dir() and p.name.startswith("run-")):
    body = "".join(p.read_text(errors="replace") for p in run.glob("*.txt")) + "".join(p.read_text(errors="replace") for p in run.glob("*.log"))
    door = {m[1]: m for m in DOOR.finditer(body)}
    rnd = {m[1]: m for m in RANDOM.finditer(body) if m[1] not in door}
    spreads = [int(m[5]) for m in door.values()]
    hidden = sum(1 for m in rnd.values() if int(m[3]) > 0)
    dists = sorted(int(m[4]) for m in door.values())
    n = len(door) + len(rnd)
    share = f"{100 * len(door) / n:.0f}%" if n else "n/a"
    print(f"{run.name}: monsters {n}, face a doorway {len(door)} ({share}), random fallback {len(rnd)} "
          f"(of which {hidden} had doors in reach but behind walls), spread range {min(spreads, default=0)}..{max(spreads, default=0)}, "
          f"door distance median {dists[len(dists) // 2] if dists else 'n/a'}")
    total_door += len(door)
    total_random += len(rnd)
n = total_door + total_random
print(f"ALL: monsters {n}, face a doorway {total_door} ({100 * total_door / n:.0f}%)" if n else "ALL: no DDFACE lines")
