# Work out the slow parts of gun drawing ahead of time

Priority: unknown
Feature: Gun materials
Order: 3
Summary: precalculate metal, wood, barrel alignment and heat glow, with fast data structures and very clean code. 20 ms is not expected yet.

Draft, not approved. Model: opus. Lane: `gunflash` 03 of 4, on the same branch, after 02.

Precalculate what changing ammo or material needs: the metal and wood masks, how the barrel lines up before and during the flash, and the
heat glow. Use fast data structures throughout, and leave the code very clean and ready for part 4. Being over 20 ms at the end is
expected and fine.

What the worker could not easily find:
- **Heat glow** is the light the flash throws on the gun (`labels['light']` and `Decomp.change`), as the F14 session reads the owner's "the
  flash shines on the metal pieces". Where it falls and how strong it is belongs to the gun; its colour and fade change with the ammo.
- **Check before caching the masks once per gun.** The Python works them out again on the lit gun for every ammo. Metal and wood came out
  the same for all ten on the 3 guns tried. The light or dark class and the whole-gun brightness figures were not checked. If any of
  these change with the ammo, caching them once per gun breaks the match.
- **For part 4,** also work out the rest of the yes/no choices here where they don't depend on the colouring: which frame is the pre-shot
  one, every label, the resize lookup, and Adamantium's lance (place, height, pixels and colours).
- Today's tint already caches its own alignment on disk (`FileCache` in `dd_tint.cpp`). Reading the Storm Uzi's pictures alone took about
  70 ms in an earlier test (`work/notes/20261206-191052.md`), so look at that step too.

Owner's words (2026-12-13): "identify precalculations that need to be made in order for this to be performant. Specifically, we're
probably going to have to cache the step that calcuates the way the pre-shot barrel aligns with the barrel during the shot. When we
last measured this, this was like a 90% of the performance."

Further clarification:
- (2026-12-08) "we need to have some kind of fast hash so we notice if the cache gets out of date"
- (2026-12-13) "For step 3 similarly once we are precalculating metals, woods, the gun barrel alignment pre and post flash frame, and
  heat glow and properly using performant data structures for everything, we likely won't be under 20ms. However, getting that lined up,
  making sure the code is very clean, is good enough."
- (2026-12-13) "the metal and wood masks aren't changed by the ammo per se but we do need to know them fast to recompute things that are
  composites of the flash for example the flash shines on the metal pieces..."
- (2026-12-13) "We also for example need to have the metal on hand because we need to fast recolor steel to ebony (same calculation) after
  switching ammos so we need them for fast calcs whether flashes use them"

Done when:
- None of the four is worked out twice for the same gun frames, including after restarting the game, and a changed sprite or converter makes
  the cache rebuild itself.
- The output still has 0 differing pixels from the Python with a full cache, an empty one, and none.
- The notes repeat part 2's times with nothing cached, with the disk cache only, and with everything in memory, and say what takes the
  time that is left.

Links: `work/notes/20261213-ammo-and-flash-handover.md` ("The `gunflash` parts", with earlier times). The reference: `gunflash` 01.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
