# A projectile keeps the damage bonus of the gun and ammo that fired it

Priority: critical
Feature: Ammo and ammo tiers; Gun materials
Order: 2
Summary: switching guns or ammo no longer changes the damage of a projectile already in the air.

Draft, not approved. Model: opus. Lane: `projectiletag` 02.

**Runs after:** `projectiletag` 01 and `ammotypes` 01, both merged. It can run at the same time as
`ammotypes` 02 and 03.

The damage bonus is looked up when a projectile hits, not when it is fired. Daggerfall sends Doom one damage bonus, for the gun in the
player's hands and the ammo loaded in it right now. Fire an Ebony rocket, switch to a pistol with Regular bullets before it lands, and
the rocket hits with the pistol's bonus. Use the gun, gun material and ammo in the projectile's tag (`projectiletag` 01) instead. This was found by
reading the code, not by testing.

Owner's words (2026-12-13): "Implement the custom ammo types and damages we discussed."

Done when:
- In the game, a rocket fired with Ebony does Ebony damage even if the player changes ammo or guns before it lands, and so does its
  explosion. The gun's own material works the same way.
- When the player doesn't switch, every gun and ammo does the damage it does today.
