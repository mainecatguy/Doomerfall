# Every shot knows its ammo, and the simple ammos work

Priority: unknown
Feature: Ammo and ammo tiers
Order: 1
Summary: each shot carries its ammo material; new damage totals for Steel and Silver bullets and shells, and Mithril.

Draft from the flash-layers session, not approved. **Waiting on:** the owner's approval. Nothing is open. **Model:** opus.

## Owner's words

- (2026-12-13) "Implement the custom ammo types and damages we discussed."
- "I'm thinking, instead of Damage Bonuses we do something like:" and then the list of effects, quoted in full in
  `work/notes/20261213-ammo-types-owner-words.md`.
- "Mithril take back to 140%"
- On barrels: "because the double shotgun fires 2 barrels it still needs to fire 2 slugs when you fire its main thing. Our pellet
  replacement effect needs to not replace the barrels, for example the quad shotgun never when firing all four barrels should fire less
  than 4 projectiles even if its firing slugs."

## What to build

The base the other ammo cards stand on. The rules are in `work/notes/20261213-ammo-types-proposal.md`, "How the numbers work" and
"Rules these need". Rockets and cells keep today's bonuses.

Done when:
- Each shot keeps the ammo it was fired with, so changing ammo while a projectile is in the air does not change that projectile.
- Steel Bullets do 120%, Silver Bullets and Shells 110%, and Mithril Bullets and Shells 140%, measured on one enemy.
- The other ammos keep today's damage until their own card.
- Bonuses that should count once per shot do so, however many times that shot hits.
- The notes list every DRLA gun that takes shells or bullets: how many barrels fire per shot, whether it fires bullets or projectiles,
  and any gun the later cards must treat specially.
- A Doom game without Daggerfall is unchanged.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
