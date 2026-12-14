# WorldLoaded is not called on ordinary event handlers restored from a save

Priority: unknown
Feature: unknown
Closed: 2026-12-13, no fix needed, from reading the code and not run: levelup 03, work/notes/20261212-092935.md

From `playercollision` 01 (run 20261204-192912), 2026-12-04.

**What is wrong:** UZDoom does not call `WorldLoaded` on ordinary (non-static) event handlers restored from a savegame (`UZDoom/src/events.cpp:667`). Fix-ups in such handlers, for example `CityExport.cs` Fit and `PlayerScale.cs` DFPlayerSize, do not run after a save is loaded.

**Evidence:** `tools/player_collision/old_radius.py`.

**What it could break:** anything that relies on `WorldLoaded` to correct state after a load (player size, map fits).

**Confidence:** high.
