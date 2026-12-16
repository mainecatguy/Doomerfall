# Parked or restored monster loses its Rifles cripple and Automatics sunder

Priority: medium
Feature: unknown
Closed: 2026-12-14, Moved to work/least-priority/cripple-and-sunder-lost-when-parked.md (owner, 2026-12-14)
Summary: Verdict: needs a fix card.

- [20261128-154910] [review] State loss: cripple does not survive area streaming or place records. Cripple lives only in the DoomerfallCripple inventory item on the monster (mods/doomerfall/src/zscript/DoomerfallRifles.zs, class DoomerfallCripple). UZDoom/src/playsim/dd_treadmill.cpp:860-897 (MakeRecord) stores a monster's health and death state but no inventory, and Restore (line 938 on) gives carried inventory back only to items. A wounded, crippled monster that is parked and restored keeps its lost health but loses its cripple and the skill 75 damage bonus, although the card says cripple lasts until the enemy dies. This could matter when hunting large monsters across chunk edges or revisits. DoomerfallSunder appears to have the same gap, and the notes do not mention it. Confidence: high from code reading for the treadmill; not tested in game, and I did not read the restore path in dd_locations.cpp.


---
Triage 2026-12-03: severity medium. Verdict: needs a fix card.
