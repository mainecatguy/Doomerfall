# Each ammo has its own muzzle flash in the game

Priority: unknown
Feature: Gun materials; Ammo and ammo tiers
Order: 3
Summary: the ten ammo flashes from the review page, in the game, for shell and bullet guns.

Draft, not approved. Model: opus. Lane: `gunflash` 03, after `gunflash` 02.

Port `tools/flash_layers/ammo_fx.py` as it stands, including every tag on a single gun. The looks and tags are listed in `work/notes/20261213-ammo-types-proposal.md`,
"Flash". Leave out the unused sparks, speckles and `TRIED` entries.

Owner's words (2026-12-13):
- "Implement this new custom flashes code."
- "we do need them to look like things that could credibly be explosions."
- "plasmatic shotguns are, as energy weapons, not part of this recolor at all in any capacity, no resize no nothing right now."
- "handling this last mile as special cases rather than perfecting the algorithm"

Done when:
- Firing any shell or bullet gun, in any gun material, shows the flash of the ammo that shot used, identical to the Python
  reference, including right after changing ammo.
- Regular ammo, and every gun that takes no ammo types, look exactly as before.
- Changing ammo causes no visible hitch. The notes give the measured time, and a short list of guns and ammos for the owner to try.

Links: `work/notes/20261213-ammo-and-flash-handover.md` ("Why the gun colours need rework"), `tools/flash_layers/README.md`.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
