# Extraction dungeon start: autosave order and paired game untested

Priority: medium
Feature: Dungeons
From: queue/extraction/done/02.opus.dungeon-start.md

Card 02 was only run standalone, not in the paired game. Door entry versus plain load, New Game or quest move is reasoned from dd_treadmill.cpp (FinishHandoff in DDTreadmill_Tick at maptime 0, before the first WorldTick). Not checked whether the autosave on dungeon entry happens after the move; if before, loading it puts the player at the entrance. Handler: DoomerfallExtractionStart.WorldLoaded/WorldTick. Confidence medium.
