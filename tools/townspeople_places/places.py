r"""Townspeople at real buildings: runs tools/townspeople_doors/doors.py against review\townspeople-places.

usage: places.py assemble | demo | run NAME --hour H [--seconds S] [--brief] | check   (as doors.py)
Uses the newest integration UZDoom (merge-gunflash), bridge and launcher (questbotb) builds (no engine change in this card) and this checkout's
Daggerfall Unity build. The run's Daggerfall log has a "town: places" line per sweep (Gothway Garden, then the City of
Daggerfall): by habit, how many people have all their places different, and how many homes or stops lack a street door.
"""
import os
import runpy
from pathlib import Path

os.environ.setdefault("QF_REVIEW", r"D:\dev\DoomDaggerfall-loop\review\townspeople-places")
for key, value in (("QF_UZ", r"merge-gunflash\uzdoom"), ("QF_BRIDGE", r"questbotb\bridge"), ("QF_LAUNCHER", r"questbotb\launcher")):
    os.environ.setdefault(key, value)
runpy.run_path(str(Path(__file__).resolve().parents[1] / "townspeople_doors" / "doors.py"), run_name="__main__")
