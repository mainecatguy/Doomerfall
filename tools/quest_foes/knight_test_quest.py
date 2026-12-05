"""Writes P0B10L7T, a test copy of P0B10L07 (the knight Intimidation quest), into an assembled review build only.

The original cannot start in the quest_foes test house: it needs a local Vampire_Clan person and a dungeon2/dungeon15
place (QuestMachine.ParseQuest fails there). The copy changes only those: _vamp_ and _knight_ become remote Resident2
people, and _mondung_ any remote dungeon. The foe, injured, restrain foe and killed tasks are the original's.
Usage: python tools/quest_foes/knight_test_quest.py <review folder>   (for example review/quests-calmed2)
"""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
review = Path(sys.argv[1])
text = (REPO / "daggerfall-unity-master" / "Assets" / "StreamingAssets" / "Quests" / "P0B10L07.txt").read_text(errors="replace")
for old, new in (("Person _vamp_ factiontype Vampire_Clan local", "Person _vamp_ group Resident2 remote"),
                 ("Person _knight_ face 69 factiontype Knightly_Guard male remote", "Person _knight_ group Resident2 remote"),
                 ("Place _mondung_ remote dungeon2,dungeon15 only", "Place _mondung_ remote dungeon")):
    assert old in text, old
    text = text.replace(old, new)
text = text.replace("P0B10L07", "P0B10L7T")
out = review / "dfu" / "DaggerfallUnity_Data" / "StreamingAssets" / "Quests" / "P0B10L7T.txt"
out.write_text(text)
print("wrote", out)
