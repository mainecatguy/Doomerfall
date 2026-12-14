# Groundwork for the new ammo types

Priority: critical
Feature: Ammo and ammo tiers
Order: 1
Summary: shells, bullets, rockets and cells can each have their own bonus for a material, plus a list of the guns and their barrels.

Draft, not approved. Model: opus. Lane: `ammotypes` 01.

**Runs after:** nothing. It can start now, next to `projectiletag` 01.

Ammo materials already work: guns load them, use them up, and get their damage bonus. But each material has one damage bonus for all four kinds
of ammo (`Tiers` in `DoomerfallAmmoTiers.cs`), and Ebony shells and Ebony bullets are about to need different ones. Give each kind its own.

The ammo and material code will become its own Doom mod later (`work/backlog/ammo-and-materials-mod.md`), so keep it in its own files.

This can run at the same time as `projectiletag` 01, which is reworking how projectiles are tagged. Don't change the tagging
(`DoomerfallShots.zs`, `dd_shotsource.cpp`) here.

The later cards also need a list of the guns. Shells will set how many projectiles each barrel fires, and DRLA fires all of a gun's
barrels in one call, so its code doesn't show how many there are.

Owner's words (2026-12-13):
- "Implement the custom ammo types and damages we discussed."
- "One thing I am concerned about is I do eventually want to extract this ammo and material type code to work bug free as a
  separate doom mod from the rest of doomerfall. So I would like us to make sure we're doing this tagging in a way that is something that
  when we go make that mod we can pick up. Also take a backlog for that."
- "Tagging cleanup approved. Card 1 I am concerned about these 2 conflicting though if they are done in parallel. Is there a part where we
  have a card we could do in parallel with card 1?"

Done when:
- Shells, bullets, rockets and cells can each have their own bonus for a material, and every ammo still does the damage it does today.
- Doom without Daggerfall is unchanged.
- The notes list whatever the ammo and material code still needs from Daggerfall, the rest of our mod or our engine changes, and why.
- The notes list every DRLA gun that takes shells or bullets, with its number of barrels, whether it fires bullets or projectiles, and
  anything unusual about it.

Links: `work/notes/20261213-ammo-types-proposal.md` (what the later cards will build).

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
