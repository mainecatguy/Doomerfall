# Gun colours and ammo flashes in the engine, on a branch

Priority: unknown
Feature: Gun materials; Ammo and ammo tiers
Order: 1
Summary: the Python splitter, gun colours and ammo flashes ported to UZDoom, clean and readable, not merged.

Draft, not approved. Model: opus. Lane: `gunflash` 01 of 4. **Waiting on:** the branch `material-tint-f14`
being on `integration`, which brings `tools/flash_layers`.

The game's gun colours and the new flash code decide differently which pixels are gun and which are flame, so they can't be used
together. Port `tools/flash_layers` in place of today's firing-frame method (`UZDoom/src/dd_tint*.cpp`) for shell and bullet guns:
the splitter (`decompose.py`), the gun's colour with the flash's light on it (`gun_metal.py`), and the ammo flashes with every tag on a
single gun (`ammo_fx.py`). Leave out the unused sparks, speckles and `TRIED` entries. Parts 2 to 4 are about speed; this one isn't.

Owner's words (2026-12-13):
- "Port it to the engine in a branch without merging, ensure while doing so it's refactored to be clean and readable."
- "Rework materials code to be compatible with this flash code (it largely isn't right now)"
- "Implement this new custom flashes code."
- "All this work needs to happen in a way where effectively we're quietly redrawing the gun based on equipped ammo and weapon material in
  a way which quietly intercepts attempts to read data, which is how it currently works in the C++ code."
- "plasmatic shotguns are, as energy weapons, not part of this recolor at all in any capacity, no resize no nothing right now."
- "Basically, handling this last mile as special cases rather than perfecting the algorithm."

Done when:
- The engine's frames match the Python for every shell and bullet gun, with all ten ammos, untinted and in all eight materials. In the
  game, reloading to another ammo changes the flash.
- Guns that take no ammo types, floor guns, inventory pictures, and the game without DRLA or without Daggerfall look exactly as they do
  today.
- A review page drawn from the engine's output shows every shell and bullet gun in all eight materials, for the owner, who has only seen
  the new look on normal and Ebony guns.

Links: `work/notes/20261213-ammo-and-flash-handover.md` ("Why the gun colours need rework"), `tools/flash_layers/README.md`.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
