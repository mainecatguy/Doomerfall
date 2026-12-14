# Groundwork for the new ammo types

Priority: unknown
Feature: Ammo and ammo tiers
Order: 1
Summary: a projectile keeps the damage bonus of the ammo it was fired with, and shells and bullets can have different bonuses. No ammo's bonus changes yet.

Draft, not approved. Model: opus. Lane: `ammotypes` 01.

Ammo materials already work: guns load them, use them up, and get their damage bonus. The next cards give every material its own effect, and
two things are in the way. Both were found by reading the code, not by testing.

1. **The damage bonus is looked up when a projectile hits, not when it is fired.** Daggerfall sends Doom one damage bonus, for the gun in
   the player's hands and the ammo loaded in it right now. Fire an Ebony rocket, switch to a pistol with Regular bullets before it
   lands, and the rocket hits with the pistol's bonus. A projectile must keep the bonus of the gun and ammo that fired it. Projectiles
   already carry a tag saying which gun fired them (`DoomerfallShots.zs`), which is a natural place for this.
2. **Each material has one damage bonus for all four kinds of ammo** (`Tiers` in `DoomerfallAmmoTiers.cs`). Ebony shells and Ebony bullets
   are about to need different ones.

The later cards also need a list of the guns. Shells will set how many projectiles each barrel fires, and DRLA fires all of a gun's
barrels in one call, so its code doesn't show how many there are.

Owner's words (2026-12-13): "Implement the custom ammo types and damages we discussed."

Done when:
- In the game, a rocket fired with Ebony does Ebony damage even if the player changes ammo or guns before it lands.
- Shells, bullets, rockets and cells can each have their own bonus for a material, and every ammo still does the damage it does today.
- The notes list every DRLA gun that takes shells or bullets, with its number of barrels, whether it fires bullets or projectiles, and
  anything unusual about it.

Links: `work/notes/20261213-ammo-types-proposal.md` (what the later cards will build).

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
