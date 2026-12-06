"""Test helper (pile network-event repro, 2026-12-05): rewrites a doomerfall.pk3 with the mod files from before the
pile and door change (commit 594c6cc0), so a pre-fix UZDoom build shows its piles while it reproduces the crash.

usage: old_pile_mod.py PK3
"""
import subprocess
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
BEFORE = "594c6cc0"
FILES = {"zscript/DoomerfallItems.zs", "zscript/DoomerfallLockpick.zs", "MAPINFO.txt"}

pk3 = Path(sys.argv[1])
old = {name: subprocess.check_output(["git", "-C", str(REPO), "show", f"{BEFORE}:mods/doomerfall/src/{name}"]) for name in FILES}
with zipfile.ZipFile(pk3) as z:
    entries = [(i, z.read(i.filename)) for i in z.infolist()]
with zipfile.ZipFile(pk3, "w", zipfile.ZIP_DEFLATED) as z:
    for info, data in entries:
        z.writestr(info, old.get(info.filename, data))
print("old pile mod files written into", pk3)
