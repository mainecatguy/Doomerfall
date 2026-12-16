# Towns and dungeons you've already visited get converter fixes

Priority: high
Feature: Load times and performance
Closes: 20261203-town-cache-no-converter-version.md
Summary: rebuild saved town and dungeon maps when the converter that made them has changed.

Draft, waiting for the owner's review. Model: opus. Lane: `towncache` 01, after `savefallback` 01.

The game keeps the map it makes of each town and dungeon. When we fix the converter that makes them, places already kept stay as they were, so fixes never
reach them and can look broken in play tests. Nothing in the kept map says which converter made it.

Owner's words:
- 2026-12-14, on this draft and its known problem: "Agree." The way to keep such saves usable is its own card, `work/queue/savefallback/01.opus.load-daggerfall-save-alone.md`.
- 2026-12-14: "Please fix as a high priority, take it to refinement."
- 2026-12-03: it was put off until before release; the 2026-12-14 answer replaces that.

**Why it waits:** a save made inside a dungeon only fits the exact map it was made on, so this card would make the game refuse more of them. `savefallback` 01 makes those saves
load from their Daggerfall half instead.

Done when:
- After the converter changes, a place that was kept before is made again the next time it is needed, and a place made by the same converter is not.

Links: `work/oversights/20261203-town-cache-no-converter-version.md`, `work/oversights/20261212-converter-change-breaks-dungeon-saves.md`, `UZDoom/src/playsim/dd_towncache.cpp`.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done and what remains.
