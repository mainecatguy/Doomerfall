# The new gun colours run in the game

Priority: unknown
Feature: Gun materials and flashes
Order: 2
Summary: the approved splitter and material colours ported to UZDoom, with Regular flashes only.

Draft from the flash-layers session, not approved. **Waiting on:** `gunflash-01`, approved by the owner. **Model:** opus.

## Owner's words

- (2026-12-13) "Rework materials code to be compatible with this flash code (it largely isn't right now)"

## What to build

Port `gunflash-01`'s splitter and material colours to the engine's tint code (`UZDoom/src/dd_tint*.cpp`), in place of its current
firing-frame method for shell and bullet guns. Keep the layers apart, so the next card can change the flash without redoing the gun.

Done when:
- The game's frames are identical to the Python reference for every gun, frame and material, checked the way `-ddtinttest` does today.
- A coloured gun never shows an uncoloured frame, and floor guns and inventory pictures look as they do now.
- Preparing a gun takes no longer than today, cold and from the cache. The notes give both times before and after.
- Without DRLA or without Daggerfall, nothing changes.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
