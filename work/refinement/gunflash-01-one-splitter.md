# Gun colours and ammo flashes split a firing frame the same way

Priority: unknown
Feature: Gun materials and flashes
Order: 1
Summary: one Python reference draws any gun material with any ammo flash, for the owner to review.

Draft from the flash-layers session, not approved. **Waiting on:** this branch's tools being on `integration`. **Model:** opus.

## Owner's words

- (2026-12-13) "Rework materials code to be compatible with this flash code (it largely isn't right now)"
- (2026-12-13) "Gun colors, this isn't done. We're rebuilding this whole system."
- (2026-12-13) "be careful to ensure we keep this code clean as its very complex code."
- (2026-12-13) "Basically, handling this last mile as special cases rather than perfecting the algorithm."

## What to build

Python only. Nothing changes in the game yet.

- `tools/flash_layers/decompose.py` decides what is gun, light, flash and halo. The material colours the gun and the light on it.
  The ammo changes the flash.
- Start from `tools/flash_layers/gun_metal.py`, which already does this but has only been reviewed on Ebony.
- Guns that take no ammo types (energy, rocket, nano and plasmatic) keep the colours they have now.

Done when:
- One script draws any shell or bullet gun in its own metal and in all eight tinted materials, with all ten ammos.
- Regular ammo on an untinted gun matches DRLA's own frames within the limits of `check_all.py`.
- Guns that take no ammo types come out identical to today's reference (`tools/material_tint/final`).
- A review page shows every shell and bullet gun in all eight materials, and the owner has approved it. The owner approved today's
  coloured firing frames on 2026-12-07, and this changes them.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
