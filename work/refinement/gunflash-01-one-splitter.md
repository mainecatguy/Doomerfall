# Gun colours and ammo flashes split a firing frame the same way

Priority: unknown
Feature: Gun materials
Order: 1
Summary: one Python reference draws any gun material with any ammo flash, for the owner to review.

Draft, not approved. Model: opus. Lane: `gunflash` 01. **Waiting on:** the branch `material-tint-f14` being on `integration`, which brings
`tools/flash_layers`.

The game's gun colours and the new flash code decide differently which pixels are gun and which are flame, so they can't be used
together. Join them in Python first. Nothing changes in the game yet.

Start from `tools/flash_layers/gun_metal.py`, which already joins the two but has only been reviewed on Ebony. Guns that take no
shells or bullets (energy, rocket, nano and plasmatic) keep the colours they have now.

Owner's words (2026-12-13):
- "Rework materials code to be compatible with this flash code (it largely isn't right now)"
- "Gun colors, this isn't done. We're rebuilding this whole system."
- "be careful to ensure we keep this code clean as its very complex code."
- "Basically, handling this last mile as special cases rather than perfecting the algorithm."

Done when:
- One script draws any shell or bullet gun in its own metal and in all eight tinted materials, with all ten ammos, and a review
  page shows them all. This changes coloured firing frames the owner approved on 2026-12-07, so `gunflash` 02 waits for the owner's
  review of that page.
- Regular ammo on an untinted gun matches DRLA's own frames within the limits of `check_all.py`.
- Guns that take no ammo types come out identical to today's reference (`tools/material_tint/final`).

Links: `work/notes/20261213-ammo-and-flash-handover.md` ("Why the gun colours need rework"), `tools/flash_layers/README.md`.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
