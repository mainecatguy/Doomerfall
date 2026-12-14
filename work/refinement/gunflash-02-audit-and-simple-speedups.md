# Audit the new gun drawing code, then make the simple speed-ups

Priority: unknown
Feature: Gun materials
Order: 2
Summary: a readability audit with fixes, simple optimisations, and worst-case times. No speed target.

Draft, not approved. Model: opus. Lane: `gunflash` 02 of 4, on 01's branch.

Do the audit first, reading the code fresh, and fix what it finds. Then make the simple speed-ups and measure. Leave caching to part 3
and the graphics card to part 4.

**There is no speed target here.** The 20 ms goal belongs to part 4 and can't be reached in this part. Don't trade clean code for speed.

Owner's words (2026-12-13): "Audit cleanliness and readability of the code. Then, apply relatively simple performance optimizations and
measure worst cases, such as the storm pistol or whatever."

Further clarification (2026-12-13):
- On the 20 ms goal: "This is... not going to get here yet and we need to set that expectation, this is not card 02's goal and it will be
  impossible for it to do this before most likely part 4."

Done when:
- The notes list what the audit found, what was changed, and what was left and why.
- The output still has 0 differing pixels from the Python on every gun, ammo and material.
- The notes give times in the engine before and after, for equipping a gun and for changing ammo, with nothing of the gun in memory, and how
  they divide between steps, reading the pictures included. They cover the slowest guns found by timing every gun, and the Storm Uzi and
  Storm Pistol.

Links: `work/notes/20261213-ammo-and-flash-handover.md` ("The `gunflash` parts", with earlier times). The reference: `gunflash` 01.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
