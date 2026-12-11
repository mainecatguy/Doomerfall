# Outdoor packs: kept packs only grow (review flags from `outdoorpacks` 02)

From the manager, 2026-12-03. Raised by the reviewer of `outdoorpacks` 02 (run 20261203-135151), not measured yet.

1. **Saves and re-sends grow.** Kept outdoor packs only accumulate. Dead random packs and their death records are
   never retired (`DoomerfallMonsters.cs`: the only `questAmbushes.Remove`, line 590, is for older saves).
   `SendOutdoor` (lines 609-663) walks every record on each poll and re-sends every pack after going outdoors or
   loading. Possible results: saves that keep growing, a hitch on loading or leaving a building, and pressure on the
   bridge outbox cap of 16384 (`bridge/doomerfall_bridge.h:40`). Confidence: high that it grows; low to medium that
   players notice soon.
2. **Re-show cost.** `SpawnOutdoor` (`UZDoom/src/dd_monsters.cpp` from line 610) resets `pack.live` whenever the spot
   stops being shown or the map changes. Each re-show then walks all actors at least twice and plans again, even
   when every member is dead or kept. Plans take 8 to 11 ms the first time and 0.6 to 3 ms after. Crossing a
   loaded-window edge often, or an area with many packs, could hitch repeatedly. Confidence: medium.

Related open owner question: whether untouched packs expire. Retiring fully dead packs is separate from that question,
and needs no design input: a dead pack has nothing left to keep. Suggested card: retire fully dead packs, skip
re-planning fully dead or kept packs, and measure save size and re-show time with many packs.

Retired 2026-12-10: the grid-pack redo (outdoorredo 02) stopped storing random packs, so the growth no longer applies; quest ambush records are small and dropped when the quest ends (owner: nothing to do). Dead-code cleanup: `work/queue/cleanup/01.sonnet.remove-old-random-pack-code.md`.
