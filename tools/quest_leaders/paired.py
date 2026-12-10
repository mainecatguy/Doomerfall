"""Paired quest-leader test (questsfull 05): quest_foes.py on this lane's builds, in its own review folder.

  python tools/quest_leaders/paired.py assemble
  python tools/quest_leaders/paired.py check
  python tools/quest_leaders/paired.py run NAME --quest M0C00Y11 --kills 2
  python tools/quest_leaders/paired.py run NAME2 --quest M0C00Y11 --load <autosave from NAME>

M0C00Y11 puts a Giant Scorpion (table leader: Spider Mastermind, too wide for a house) in The Woodwing Residence.
--kills 2 kills one follower and the leader, then the route leaves and goes back in: the log's DDENC leader line shows
the house stand-in, and QFREENTRY shows the living followers that came back.
"""
import os
import runpy
import sys
from pathlib import Path

os.environ.setdefault("QF_REVIEW", r"D:\dev\DoomDaggerfall-loop\review\questleaders")
os.environ.setdefault("QF_UZ", "uzdoom-qf5")
os.environ.setdefault("QF_BRIDGE", "bridge-qf5")
os.environ.setdefault("QF_LAUNCHER", "launcher-qf5")
sys.argv[0] = str(Path(__file__).parents[1] / "quest_foes" / "quest_foes.py")
runpy.run_path(sys.argv[0], run_name="__main__")
