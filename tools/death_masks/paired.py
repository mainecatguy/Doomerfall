"""The quest-foe paired test (tools/quest_foe_changes/paired.py) on this lane's builds, in review\\death-masks.

  python tools/death_masks/build.py
  python tools/death_masks/paired.py assemble
  python tools/death_masks/paired.py run NAME --quest M0C00Y11 --kills 1 --seed 5000 --seedpack 50
  python tools/death_masks/paired.py check
The Daggerfall log's "monsters: list" lines give each whole list's events, bytes and send time.
"""
import os
import runpy
import sys
from pathlib import Path

os.environ.setdefault("QF_REVIEW", r"D:\dev\DoomDaggerfall-loop\review\death-masks")
os.environ.setdefault("QF_UZ", "uzdoom-bugfixb")
os.environ.setdefault("QF_BRIDGE", "bridge-bugfixb")
os.environ.setdefault("QF_LAUNCHER", "launcher-bugfixb")
sys.argv[0] = str(Path(__file__).parents[1] / "quest_foe_changes" / "paired.py")
runpy.run_path(sys.argv[0], run_name="__main__")
