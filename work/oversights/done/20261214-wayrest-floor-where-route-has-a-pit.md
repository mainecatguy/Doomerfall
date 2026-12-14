# In Wayrest's castle the map has a floor where the route data has a pit

Priority: high
Feature: Dungeons
From: queue/questbotb/done/02.opus.find-and-reach-things.md
Closed: 2026-12-14, by 01.opus.floor-where-there-should-be-a-pit.md in lane dungeonpits

Near (-637, 1859) in Wayrest (map DDSHETH7), the test bot's walk data has a pit down to height 96, but Doom's map has solid floor at height 384. The bot stood there twice and could not go down, so the main quest enemy of S0000501 below it was not reached. No door or moving part lies within 40 units. `tools/dungeon_converter/Program.cs` takes its route points from the grid pass and the collision from `RunExactShape`, so the two can disagree. Not checked: which one matches Daggerfall, and whether a player has another way down. Evidence: `work/notes/20261214-010210.md` (on branch `agent/questbotb-20261214-010210` until it is merged). Confidence medium-high.

A second place that may be the same fault (manager, 2026-12-14): in Woodborne Hall (map DDSHDQWB, stage S0000015) the bot stopped at x 1306.5 near (1306, 936), heights 1152 to 1220, on every one of some 20 tries to walk west to (1284, 936), (1236, 912) and (924, 888), which its walk data calls open. It never reached the quest enemy Woodborne at (2442, 5106, 1344). Not checked whether a door or a step is there. Output: `D:\dev\DoomDaggerfall-loop\mqrun2.log`.
