# Work out the slow parts of gun drawing ahead of time

Priority: unknown
Feature: Gun materials
Order: 3
Summary: find and cache what does not depend on the material or ammo, the barrel alignment first.

Draft, not approved. Model: opus. Lane: `gunflash` 03 of 4, on the same branch, after 02.

Find what each step depends on (the gun only, the material, or the ammo) and cache what is worth caching, the alignment first. Today's
tint already caches its own alignment on disk, so build on that (`FileCache` in `dd_tint.cpp`). Reading
the Storm Uzi's pictures alone took about 70 ms in an earlier test (`work/notes/20261206-191052.md`), so that step needs an answer too.

Owner's words (2026-12-13): "identify precalculations that need to be made in order for this to be performant. Specifically, we're
probably going to have to cache the step that calcuates the way the pre-shot barrel aligns with the barrel during the shot. When we
last measured this, this was like a 90% of the performance."

Further clarification (2026-12-08): "we need to have some kind of fast hash so we notice if the cache gets out of date"

Further clarification (2026-12-13, on what the 20 ms covers): "yes, 20ms for everything, the idea is really that we should be able to
change ammo and get the gun redrawn accordingly without it in memory without stuttering"

So time it from the change of gun, material or ammo until every frame of the gun is ready to draw, with nothing of that gun in memory.
Reading its pictures and sending the result to the graphics card count. The disk cache may be used, since the owner asked for
precalculation.

Done when:
- The alignment is never worked out twice for the same gun frames, including after restarting the game, and a changed sprite or converter
  makes the cache rebuild itself.
- The output is identical with a full cache, an empty one, and none.
- The notes repeat part 2's times with nothing cached, with the disk cache only, and with everything in memory, and say plainly whether
  the worst case is under 20 ms with the disk cache filled. That decides whether part 4 runs.

Links: `work/notes/20261213-ammo-and-flash-handover.md` ("The `gunflash` parts", with earlier times).

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
