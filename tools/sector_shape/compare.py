"""Run today's dungeon converter on the research set and print its sector, line, accuracy and time figures.

Usage: python tools/sector_shape/compare.py <DungeonConverter.dll> <scratch out dir>
Research only (work/notes/20261202-221452.md).
"""
import os
import re
import subprocess
import sys
import time

DUNGEONS = ["Privateer's Hold", "Scourg Barrow", "#1001", "#630439035", "#6634853", "#19021260"]
KEEP = re.compile(r"^(sectors|boundary|real wall|vertically|open cells|sloped spans|chains|grid:)")


def main():
    dll, out = sys.argv[1], sys.argv[2]
    for name in DUNGEONS:
        prof = os.path.join(out, "profile.txt")
        if os.path.exists(prof):
            os.remove(prof)
        start = time.perf_counter()
        run = subprocess.run(["dotnet", dll, name, "--out", out], capture_output=True, text=True,
                             env=dict(os.environ, DD_PROFILE=prof))
        took = time.perf_counter() - start
        print(f"== {name}  exit {run.returncode}  wall {took:.1f} s")
        for line in run.stdout.splitlines():
            if KEEP.match(line):
                print("  " + line)
        if os.path.exists(prof):
            stages = [ln.split() for ln in open(prof)]
            print("  stages ms: " + ", ".join(f"{s[1]} {float(s[2]):.0f}" for s in stages))


if __name__ == "__main__":
    main()
