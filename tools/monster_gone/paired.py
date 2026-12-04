"""Paired monster gone test (quest_foes.py on the bugfix lane's builds, in its own review folder).

  python tools/monster_gone/paired.py assemble
  python tools/monster_gone/paired.py run NAME --quest M0C00Y11 --kills 3 --gone
  python tools/monster_gone/paired.py run NAME2 --quest M0C00Y11 --load <autosave from NAME> --gone

--gone makes route.zs destroy every corpse after the kills, so the killed monsters must stay away after leaving and
coming back, and after loading the map change autosave.
"""
import os
import runpy
import sys
from pathlib import Path

os.environ.setdefault("QF_REVIEW", r"D:\dev\DoomDaggerfall-loop\review\monster-gone")
os.environ.setdefault("QF_UZ", "uzdoom-dungeonrt")
os.environ.setdefault("QF_BRIDGE", "bridge-bugfix")
os.environ.setdefault("QF_LAUNCHER", "launcher-bugfix")
sys.argv[0] = str(Path(__file__).parents[1] / "quest_foes" / "quest_foes.py")
runpy.run_path(sys.argv[0], run_name="__main__")
