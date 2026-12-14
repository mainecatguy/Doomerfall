# Parts of the quest target protection fix nobody has tested

Priority: medium
Feature: Two games, one world
From: notes/20261214-114038.md

The fix is merged: `DD_BridgeFrame` (`UZDoom/src/dd_bridge.cpp`) undoes UZDoom's player prediction, runs, and predicts again on every frame of a Daggerfall session. Not tested:
- **Monsters fighting around a quest target.** `tools/quest_shield/quest_shield.py run` fails its setup twice in two tries on this build ("the quest foe was put beside a war army"): `MoveNear` can't place the foe by a war monster, so it was never in the crossfire. The other 12 cases pass. Looks like a test problem, not checked.
- **Speed when the processor is the limit.** Measured in Privateer's Hold with DRLA: median frame 6.4 to 6.6 ms at the start and 5.9 to 6.1 ms with every item, inside the noise. The graphics card was the limit there, so a small processor cost would not show.
- **Outdoor monster packs being removed, and the player staying frozen while a new game loads.** The same change should fix both; the freeze was only seen to release.
- **How smooth mouse look and walking feel.** Needs a person.
- A later UZDoom merge could lose the hooks in `dobject.cpp` and `p_user.cpp`. `-ddpredictalarmtest` would show it.

Logs: `D:\dev\DoomDaggerfall-loop\questshield-measure`. Confidence: high that these are untested; no bug is known.
