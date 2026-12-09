"""Paired quest-foe test for the monster changes lists (quest_foes.py on this lane's builds, in its own review folder).

  python tools/quest_foe_changes/build.py
  python tools/quest_foe_changes/paired.py assemble
  python tools/quest_foe_changes/paired.py run NAME --quest M0C00Y11 --kills 3 [--seed 1000]
  python tools/quest_foe_changes/paired.py run NAME2 --quest M0C00Y11 --load <autosave from NAME> [--seed 1000]

--seed N gives Daggerfall -dfmonsterseed N: N made-up follower deaths recorded in the building first, so the log shows
what each death costs in a place with many recorded deaths ("monsters: list" and "monsters: changes" lines).
"""
import os
import runpy
import sys
from pathlib import Path

os.environ.setdefault("QF_REVIEW", r"D:\dev\DoomDaggerfall-loop\review\questfoe-delta")
os.environ.setdefault("QF_UZ", "uzdoom-shoplvl")
os.environ.setdefault("QF_BRIDGE", "dmgstack-bridge")
os.environ.setdefault("QF_LAUNCHER", "launcher-qfoe")
for flag, df_flag in (("--seed", "-dfmonsterseed"), ("--seedpack", "-dfmonsterseedpack")):  # --seedpack N: N seeded deaths to a pack
    if flag in sys.argv:
        at = sys.argv.index(flag)
        os.environ["QF_EXTRA_DF"] = (os.environ.get("QF_EXTRA_DF", "") + " " + df_flag + " " + sys.argv[at + 1]).strip()
        del sys.argv[at:at + 2]
if "--seedreal" in sys.argv:  # the seeded deaths go on the dungeon's real placements (-dfmonsterseedreal)
    os.environ["QF_EXTRA_DF"] = (os.environ.get("QF_EXTRA_DF", "") + " -dfmonsterseedreal").strip()
    sys.argv.remove("--seedreal")
sys.argv[0] = str(Path(__file__).parents[1] / "quest_foes" / "quest_foes.py")
runpy.run_path(sys.argv[0], run_name="__main__")
