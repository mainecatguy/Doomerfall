# Quest people placed in a dungeon do not appear in Doom

Priority: high
Feature: Daggerfall quests
From: queue/questbotb/done/02.opus.find-and-reach-things.md
Closed: 2026-12-14, by 01.opus.appear-in-dungeons.md in lane questpeople

With main quest stage S0000501 set up by the test switches, Daggerfall said Lord K'avar was placed in Wayrest's castle, but `DoomerfallNpcs` told Doom "0 present and 0 quest-placed", so he was not there. Look at `DoomerfallNpcs.Update` and `AddPlaced` (it needs an active StaticNPC under the dungeon with a nonzero `QuestIdOf`). Other quest people who wait in dungeons could be missing too. Seen only through the test switches, which start the quest mid-way, so it may not happen in normal play. Evidence: `work/notes/20261214-010210.md` (on branch `agent/questbotb-20261214-010210` until it is merged). Confidence medium.
