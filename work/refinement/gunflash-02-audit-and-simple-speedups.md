# Audit the new gun drawing code, then make the simple speed-ups

Priority: unknown
Feature: Gun materials and flashes
Order: 2
Summary: a readability audit with fixes, simple optimisations, and worst-case times.

Draft from the flash-layers session, not approved. Part 2 of 4. **Waiting on:** `gunflash-01`. **Model:** opus.

## Owner's words (2026-12-13)

- "Audit cleanliness and readability of the code. Then, apply relatively simple performance optimizations and measure worst cases, such as
  the storm pistol or whatever."
- The target, from part 4: "it takes less than 20 msec to render the worst case".
- "yes, 20ms for everything, the idea is really that we should be able to change ammo and get the gun redrawn accordingly without it in memory
  without stuttering"

## What to build

Same branch as part 1. Do the audit first, as someone reading the code fresh, and fix what it finds. Then optimise. Leave caching
to part 3 and the GPU to part 4.

**How the 20 ms is measured:** from the moment the gun, its material or its ammo changes until every frame of the gun is ready to draw, with
nothing of that gun in memory. Reading its pictures and sending the result to the graphics card count. The disk cache may be used, once part 3 has made it.

Done when:
- The notes list what the audit found and what was changed, and what was left and why.
- The output is identical to part 1's on every gun, ammo and material.
- The notes give times before and after, in the engine, for the slowest guns found by timing every gun. Include the Storm Uzi, the Storm
  Pistol and the Nanomachic. Give the whole set, the firing frames alone, and how the time divides between steps.
- Equipping a gun and changing ammo are timed separately, both measured as above, with reading the pictures shown on its own.
- The code is still as readable as after the audit.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
