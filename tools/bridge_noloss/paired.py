"""Paired runs for the no-loss bridge (quest_foes.py on this lane's builds, in its own review folder).

  python tools/bridge_noloss/build.py
  python tools/bridge_noloss/paired.py assemble
  python tools/bridge_noloss/paired.py run NAME --quest M0C00Y11 --kills 3 [--seed 1000] [--short]

--seed N gives Daggerfall -dfmonsterseed N (N recorded deaths in the building first: a large monster list on entry).
--short gives Doom -dfshortrecordtest: every place record from Daggerfall counts as one fact short, so each must be
reported as a BRIDGE FAULT and not used (the place is built from Doom's cache).
"""
import os
import runpy
import sys
from pathlib import Path

os.environ.setdefault("QF_REVIEW", r"D:\dev\DoomDaggerfall-loop\review\bridge-noloss")
os.environ.setdefault("QF_UZ", "uzdoom-noloss")
os.environ.setdefault("QF_BRIDGE", "bridge-noloss")
os.environ.setdefault("QF_LAUNCHER", "launcher-noloss")
if "--seed" in sys.argv:
    at = sys.argv.index("--seed")
    os.environ["QF_EXTRA_DF"] = "-dfmonsterseed " + sys.argv[at + 1]
    del sys.argv[at:at + 2]
if "--short" in sys.argv:
    sys.argv.remove("--short")
    os.environ["QF_EXTRA_UZ"] = "-dfshortrecordtest"
sys.argv[0] = str(Path(__file__).parents[1] / "quest_foes" / "quest_foes.py")
runpy.run_path(sys.argv[0], run_name="__main__")
