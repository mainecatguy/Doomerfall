# Audit the new gun drawing code, then make the simple speed-ups

Priority: unknown
Feature: Gun materials
Order: 2
Summary: a readability audit with fixes, simple optimisations, and worst-case times.

Draft, not approved. Model: opus. Lane: `gunflash` 02 of 4, on 01's branch.
**Waiting on:** what the 20 ms covers (`work/questions/20261213-gun-drawing-20-ms.md`).

Do the audit first, reading the code fresh, and fix what it finds. Then optimise. Leave caching to part 3 and the GPU to part 4.

Owner's words (2026-12-13): "Audit cleanliness and readability of the code. Then, apply relatively simple performance optimizations and
measure worst cases, such as the storm pistol or whatever."

Done when:
- The notes list what the audit found, what was changed, and what was left and why.
- The output is identical to part 1's on every gun, ammo and material.
- The notes give times in the engine before and after, for equipping a gun and for changing ammo, and how they divide between steps.
  They cover the slowest guns found by timing every gun, and the Storm Uzi and Storm Pistol.

Links: `work/notes/20261213-ammo-and-flash-handover.md` ("The `gunflash` parts", with earlier times).

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
