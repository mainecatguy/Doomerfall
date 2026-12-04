"""Re-score an existing exact_parity.py run (its doom_answers.txt kept) with a newer converter, without rerunning UZDoom.

Usage: python parity_rescore.py <DungeonConverter.dll> <parity out dir> [dungeon ...]
Only valid when the converter's geometry is unchanged since the answers were taken (the samples must be the same).
"""
import re
import subprocess
import sys

from exact_parity import DEFAULT

dll, out = sys.argv[1], sys.argv[2]
for name in sys.argv[3:] or DEFAULT:
    slug = re.sub(r"[^a-z0-9]", "", name.lower())
    work = f"{out}/{slug}"
    res = subprocess.run(["dotnet", dll, name, "--out", work, "--exact-parity", work + "/parity", "--parity-pitch", "8"],
                         capture_output=True, text=True)
    print(f"== {name}")
    print("\n".join(l for l in res.stdout.splitlines() if l.startswith("  ") and ":" in l and not l.startswith("    ")))
