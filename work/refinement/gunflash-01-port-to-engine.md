# Gun colours and ammo flashes in the engine, on a branch

Priority: unknown
Feature: Gun materials and flashes
Order: 1
Summary: the Python splitter, gun colours and ammo flashes ported to UZDoom, clean and readable, not merged.

Draft from the flash-layers session, not approved. Part 1 of 4. **Waiting on:** the owner's approval, and this branch's tools being on `integration`. **Model:** opus.

## Owner's words (2026-12-13)

- "Port it to the engine in a branch without merging, ensure while doing so it's refactored to be clean and readable."
- "Rework materials code to be compatible with this flash code (it largely isn't right now)"
- "Implement this new custom flashes code."
- "All this work needs to happen in a way where effectively we're quietly redrawing the gun based on equipped ammo and weapon material in a
  way which quietly intercepts attempts to read data, which is how it currently works in the C++ code."
- "handling this last mile as special cases rather than perfecting the algorithm"

## What to build

- Port `tools/flash_layers`: the splitter (`decompose.py`), the gun's colour with the flash's light on it (`gun_metal.py`), and the ammo flashes
  with every tag on a single gun (`ammo_fx.py`). Leave out the unused sparks, speckles and `TRIED` entries.
- It replaces today's firing-frame method in `UZDoom/src/dd_tint*.cpp` for shell and bullet guns. Guns that take no ammo types (energy,
  rocket, nano, plasmatic) keep the look they have now.
- Keep today's hook: the renderer asks for a gun's texture and gets the redrawn one. The answer now depends on gun, material and ammo.
- Speed is not the goal of this part. Parts 2 to 4 are about speed.

Done when:
- The engine's frames match the Python for every shell and bullet gun, all ten ammos, untinted and in all eight materials.
- Guns that take no ammo types, floor guns and inventory pictures are pixel for pixel as they are today.
- In the game, firing shows the loaded ammo's flash on the gun's material, and reloading to another ammo changes it.
- Without DRLA or without Daggerfall, nothing changes.
- A review page drawn from the engine's output shows every shell and bullet gun in all eight materials, for the owner. The owner has only
  seen the new look on normal and Ebony guns so far.
- The work is on its own branch, not merged.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
