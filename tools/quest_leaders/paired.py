"""Paired quest-leader test (questsfull 05): quest_foes.py on this lane's builds, in its own review folder.

  python tools/quest_leaders/paired.py assemble
  python tools/quest_leaders/paired.py check
  python tools/quest_leaders/paired.py run g1 --quest M0C00Y11 --kills 2 --house 8325824
  python tools/quest_leaders/paired.py run g6 --quest T0C00Y00:_mondung_ --kills 1 --leaderfirst --house 8325824
  python tools/quest_leaders/paired.py run g7 --quest T0C00Y00:_mondung_ --load <re-entry autosave from g6> --house 8325824

--house needs no save: a fresh session in Gothway Garden (Privateer's Hold's town) walks into that building (8325824 is
the guild hall; 8325798, a small House2, has no room for anything wider than radius 16 near its entry), steps to open
floor, starts the quest there, kills, leaves by the door it came in through and goes back in. The map changes autosave,
and the re-entry autosave (run/saves/auto03.zds) is the fixture for a --load run.
M0C00Y11 is a Giant Scorpion (table leader: Spider Mastermind, too wide for a building): the log's DDENC leader line
shows the house stand-in, and QFFIGHT whether it fights. T0C00Y00 is a Healer (a cheap leader, so the pack has a
follower): QFLEAVE and QFREENTRY show the living followers of the dead leader.
(The old fixture save findnpc-stage/run/saves/save18.zds no longer loads: it holds removed Light Carbine classes.)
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
