# Gun colours and ammo flashes in the engine, on a branch

Priority: unknown
Feature: Gun materials; Ammo and ammo tiers
Order: 1
Summary: the Python splitter, gun colours and ammo flashes ported to UZDoom 1:1, clean and readable, not merged.

Draft, not approved. Model: opus. Lane: `gunflash` 01 of 4. **Waiting on:** the branch `material-tint-f14`
being on `integration`, which brings `tools/flash_layers`.

The game's gun colours and the new flash code decide differently which pixels are gun and which are flame, so they can't be used
together. Port the Python into the game's gun drawing code (`UZDoom/src/dd_tint*.cpp`). Where the C++ and the Python behave differently,
the Python wins. Parts 2 to 4 are about speed; this one isn't.

**One system for every gun.** Only shell and bullet guns get new flashes for now. Energy weapons, plasmatic shotguns included, keep their
flashes as they are, and materials still colour every gun as they do now. Don't split the code in two: every gun type can still go
through the same visual processing layer, because energy weapons will get work there later.

**The Python to match** (confirmed by the F14 session, which wrote it):
- `tools/flash_layers` as of commit 71c07a97: `decompose.py`, `gun_metal.py`, `ammo_fx.py` with its tags on single guns, `recolour.py`,
  `resize.py`, `imgops.py` and `sprites.py`. `takes_ammo_types` in `viewer.py` says which 97 guns get the new flashes. The sheets, `check_all.py` and
  the rest of `viewer.py` are only review tools. Leave out the unused sparks, speckles and `TRIED` entries.
- `tools/material_tint/final/material_tint_F14.py` for the metal colours. Point `gun_metal.py` at this file first. It now imports
  `tools/material_tint/material_tint_F14.py`, which has the old Ebony and Daedric colours.
- A firing frame: `frames, _ = decompose.decompose_gun(gun)`, then `decomps = {name: d for name, _, _, d in frames}`, then
  `ammo_fx.draw(decomps, frame, ammo, gun, metal)`, with `metal` None for the gun's own look. Compare against `draw()`, not `apply()`.
- Frames that don't fire keep today's approved look (`gun_metal.tint` follows the same rule).

Owner's words (2026-12-13):
- "Port it to the engine in a branch without merging, ensure while doing so it's refactored to be clean and readable."
- "Rework materials code to be compatible with this flash code (it largely isn't right now)"
- "Implement this new custom flashes code."
- "All this work needs to happen in a way where effectively we're quietly redrawing the gun based on equipped ammo and weapon material in
  a way which quietly intercepts attempts to read data, which is how it currently works in the C++ code."
- "plasmatic shotguns are, as energy weapons, not part of this recolor at all in any capacity, no resize no nothing right now."
  (The flash rework only: see the clarification below.)
- "Basically, handling this last mile as special cases rather than perfecting the algorithm."

Further clarification (2026-12-13):
- "For card #1 let's make it clear that the solution it was using with materials, decomposition,
  flashes, etc. in its python script is the latest, to the extent C++ has functional differences python wins for now as we need that
  implementation. We should also verify functional identicalness to the python script from Ship f14 that we worked on today because his is
  the gold standard we are trying to emulate and we want 1:1 parity."
- On the plasmatic shotguns quote above: "THis statement is only applicable to the flash rework. Please clarify that. the materials
  continue to affect all guns as they do now. Also, I'm not saying bifurcate the whole code base. Keep support for other gun types but
  just note we're not changing their flash right now. Still be able to run stuff through the visual processing layer because we will be
  doing stuff with this later when it comes to energy weapons."

Done when:
- The engine's frames have 0 differing pixels from the Python, for each of the 97 guns and every firing frame, with all ten ammos, untinted and
  in all eight materials. In the game, reloading to another ammo changes the flash.
- All other guns, energy weapons included, go through the same layer and look exactly as they do today, in every material. So do floor
  guns, inventory pictures, and the game without DRLA or without Daggerfall.
- A review page drawn from the engine's output shows every shell and bullet gun in all eight materials, for the owner, who has only seen
  the new look on normal and Ebony guns.

Links: `work/notes/20261213-ammo-and-flash-handover.md` ("Why the gun colours need rework"), `tools/flash_layers/README.md`.
