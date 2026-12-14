# Work out the slow parts of gun drawing ahead of time

Priority: unknown
Feature: Gun materials and flashes
Order: 3
Summary: find and cache what does not depend on the material or ammo, the barrel alignment first.

Draft from the flash-layers session, not approved. Part 3 of 4. **Waiting on:** `gunflash-02`. **Model:** opus.

## Owner's words (2026-12-13)

- "identify precalculations that need to be made in order for this to be performant. Specifically, we're probably going to have to cache the
  step that calcuates the way the pre-shot barrel aligns with the barrel during the shot. When we last measured this, this was like a 90% of
  the performance."
- Earlier (2026-12-08): "we need to have some kind of fast hash so we notice if the cache gets out of date"

## What to build

Same branch. Sort every step by what it depends on: the gun only, the material, or the ammo. Cache what is worth caching, starting with the
alignment. The current tint already has a disk cache with such a hash (`FileCache` in `dd_tint.cpp`), so build on it.

Done when:
- The notes give a table of every step: what it depends on, its share of the time in part 2's worst case, and whether it is now cached.
- The alignment is never worked out twice for the same gun frames, including after restarting the game.
- A changed sprite or converter makes the cache rebuild itself.
- The output is identical with a full cache, an empty one, and none.
- The notes give part 2's times again, with nothing cached, with the disk cache only, and with everything in memory. They also give the
  cache's size on disk and in memory, and how long filling it for every gun takes.
- The notes say plainly whether the worst case is under 20 ms, and if not, what takes the time. That decides whether part 4 runs.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
