# The new gun colours run in the game

Priority: unknown
Feature: Gun materials
Order: 2
Summary: the reviewed splitter and gun colours in UZDoom, with Regular flashes only.

Draft, not approved. Model: opus. Lane: `gunflash` 02. **Waiting on:** `gunflash` 01, and the owner's review of its page.

Port `gunflash` 01's splitter and gun colours to the game (`UZDoom/src/dd_tint*.cpp`), replacing today's method for firing frames
of shell and bullet guns. Keep the flash apart from the gun, so the next card can change the flash without redoing the gun.

Owner's words (2026-12-13): "Rework materials code to be compatible with this flash code (it largely isn't right now)"

Done when:
- The game's frames are identical to the Python reference for every gun, frame and material, checked the way `-ddtinttest` does
  today.
- Floor guns, inventory pictures, and the game without DRLA or without Daggerfall look as they do now, and a coloured gun never
  shows an uncoloured frame.
- Preparing a gun takes no longer than today, cold and from the cache. The notes give both times before and after.

Links: `work/notes/20261213-ammo-and-flash-handover.md` ("Why the gun colours need rework"), `tools/flash_layers/README.md`.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
