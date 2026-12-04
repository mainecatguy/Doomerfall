"""Quest teleport tests on the bugfix lane's builds, in their own review folder (quest_foes.py with QF_* set).

  python tools/quest_foes/quest_move.py assemble
  python tools/quest_foes/quest_move.py run NAME --quest A0C00Y06:_hidingplace_ --teleport --set _shortdelay_ [--fail]

--fail gives Doom -dfquestmovefail: the move cannot finish, Doom must give up within seconds, Daggerfall must release,
and one save made 5 s later must commit in both games.
"""
import os
import runpy
import sys
from pathlib import Path

os.environ.setdefault("QF_REVIEW", r"D:\dev\DoomDaggerfall-loop\review\quest-move-fail")
os.environ.setdefault("QF_UZ", "uzdoom-dungeonrt")
os.environ.setdefault("QF_BRIDGE", "bridge-bugfix")
os.environ.setdefault("QF_LAUNCHER", "launcher-bugfix")
sys.argv[0] = str(Path(__file__).with_name("quest_foes.py"))
runpy.run_path(sys.argv[0], run_name="__main__")
