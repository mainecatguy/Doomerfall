"""Interior danger (owner, 2026-11-27): paired runs into buildings of the test town, a manor and a farm, printing the
level each interior was laid out at, the level inside (current, danger), a Warrior made there, the street's level before
going in (-dfbuildingleveltest) and the Doom ammo tier inside.

    python tools/shop_levels/interior_danger_runs.py [REVIEW]

Assemble first: shelf_run.py assemble --review REVIEW (add --fresh-data if REVIEW's data is older than the builds:
stale data makes every door say "This door will not open").
"""
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REVIEW = sys.argv[1] if len(sys.argv) > 1 else r"D:\dev\DoomDaggerfall-loop\review\interior-danger"
TOWN, MANOR, FARM = 7154, 6020, 7158  # Gothway Garden, Hearthfield Manor, Yeomhart Orchard
RUNS = [("h2", "House2", 0, TOWN), ("h3", "House3", 0, TOWN), ("tav", "Tavern", 0, TOWN), ("mg", "GuildHall", 1, TOWN),
        ("man1", "House1", 0, MANOR), ("man3", "House3", 0, MANOR), ("orch", "House2", 0, FARM)]
for name, kind, nth, group in RUNS:
    out = subprocess.run([sys.executable, str(HERE / "shelf_run.py"), "run", name, "--building", kind, "--nth", str(nth), "--group", str(group), "--buildinglevels", "--review", REVIEW],
                         stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace").stdout
    print("==", name, kind, group)
    for line in out.splitlines():
        if re.search(r"stopped|NDFAIL|NDDONE|interior layout|df building|df street|enemy:|exception kinds", line):
            print("  ", line[:400])
    df = Path(REVIEW) / "run" / name / "df.log"
    for line in (df.read_text(errors="replace") if df.exists() else "").splitlines():
        if "ammo: area level at map pixel (0, 0)" in line:
            print("   df", line[:300])
