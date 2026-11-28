"""Interior danger (owner, 2026-11-27): paired runs into a house, a tavern and a Mages Guild of the test town, printing
the level each interior was laid out at, the level inside (current, danger) and a Warrior made there
(-dfbuildingleveltest), plus the street's level from the Doom-side town level watch.

    python tools/shop_levels/interior_danger_runs.py [REVIEW]

Assemble first: shelf_run.py assemble --review REVIEW.
"""
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REVIEW = sys.argv[1] if len(sys.argv) > 1 else r"D:\dev\DoomDaggerfall-loop\review\interior-danger"
RUNS = [("h2", "House2", 0),("tav", "Tavern", 0), ("mg", "GuildHall", 1)]
for name, kind, nth in RUNS:
    out = subprocess.run([sys.executable, str(HERE / "shelf_run.py"), "run", name, "--building", kind, "--nth", str(nth), "--buildinglevels", "--opengl", "--review", REVIEW],
                         stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace").stdout
    print("==", name, kind)
    for line in out.splitlines():
        if re.search(r"stopped|NDFAIL|NDDONE|interior layout|df building|enemy:|exception kinds", line):
            print("  ", line[:400])
    df = Path(REVIEW) / "run" / name / "df.log"
    for line in (df.read_text(errors="replace") if df.exists() else "").splitlines():
        if "town level" in line.lower() or "area level for" in line.lower() or "ammo: area level" in line:
            print("   df", line[:300])
