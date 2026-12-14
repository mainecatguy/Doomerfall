# A load during a Recall may be cancelled only on the Daggerfall side

Priority: medium
Feature: unknown
Closed: 2026-12-13, fixed and proven in a paired run: levelup 03, work/notes/20261212-092935.md
Summary: Verdict: never run; low-medium confidence.

Source: 20261204-230234-r3-magic (card 02.opus.mark-and-recall.md).

**What is wrong:** A load during a Recall is cancelled only on Daggerfall's side. Doom is sent nothing, so its old move may carry on after the load.

**Evidence (code reading, never run):** `DoomerfallQuestStandIns.cs` `OnGameLoaded` (around line 138) releases the position-sync hold and drops the kept anchor, but sends Doom nothing. In `UZDoom/src/dd_questmove.cpp` the move state returns to idle only through `End()` (line 71), and a search of `UZDoom/src` found no cancel or reset on load. The agent did not check whether Doom's load path blocks loading during a move or otherwise stops it. The run notes say this case was not forced.

**What it could break:** If Doom accepts a load while a Recall is still travelling or going through a door, the old move could take the player to the old anchor's area while Daggerfall, no longer holding its sync, follows or fights it (save/load desync).

**Confidence:** low to medium.
