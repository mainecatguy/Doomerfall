# Castle guards are gone after saving and loading

Priority: high
Feature: Saving and loading
From: notes/20261214-savecrash.md
Closed: 2026-12-14, by 01.opus.guards-after-loading.md in lane guardsload

Loading a save made inside a dungeon with passive guards (palace guards, Orsinium orcs, Scourg Barrow residents) brings none of them back: Castle Sentinel
and Castle Daggerfall both had 0 guards after loading. Saving and loading empties a castle. Evidence: `DD_QueuePassiveGuard` (`UZDoom/src/dd_guards.cpp`) is
called only from `SpawnEncounters`, with leaders collected by `DD_MonstersEnterDungeon`, which a restored map does not go through. Until the crash
fix of 2026-12-14 (8adbda98) these saves crashed on loading, so this was hidden. Not tested: whether leaving and coming back restores them, and the
city watch in towns. Confidence: high.
