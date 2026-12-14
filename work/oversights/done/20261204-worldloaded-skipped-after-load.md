# WorldLoaded is not called on ordinary event handlers restored from a savegame

Priority: medium
Feature: unknown
Closed: 2026-12-13, no fix needed, from reading the code and not run: levelup 03, work/notes/20261212-092935.md
Summary: Verdict: the old player radius is fixed; other handlers not audited.

Source: 20261204-192912 playercollision reports, rounds 1-6, 8 and 9 (card 01.opus.daggerfall-map-player-collision.md).

What is wrong: UZDoom does not call WorldLoaded on ordinary (non-static) event handlers restored from a savegame (UZDoom/src/events.cpp:667), so fix-ups in such handlers, for example CityExport.cs Fit and PlayerScale.cs DFPlayerSize, do not run after a save is loaded.

Evidence: tools/player_collision/old_radius.py with the old overworld.pk3 kept radius 10.5 after a load. The round 9 report says an old 10.5 radius is now reset when a save is loaded; other handlers were not audited.

Could break: any load-time fix-up that relies on WorldLoaded in a non-static handler.

Confidence: high for the engine behaviour.
