# Every shot knows which ammo it was fired with

Priority: unknown
Feature: Ammo and ammo tiers
Order: 1
Summary: groundwork for the new ammo types. No ammo's damage changes yet.

Draft, not approved. Model: opus. Lane: `ammotypes` 01.

Each material of shell and bullet is getting its own effect. Today there is one damage bonus per material, shared by all four kinds of
ammo, and it follows the gun in hand rather than the shot. Build what the next cards need: the ammo travels with the shot, and
shells and bullets can have different rules. The rules are in `work/notes/20261213-ammo-types-proposal.md`, "How the numbers work" and "Rules these need", except rules 1 and 2. The game
designer worked those out from the existing skill rules (`gamedesign/decisions/20261213-ammo-types-triage.md`):
- The Pistols bonus counts once per shot and is always exactly 100.
- Automatics' +25 and +7 count once per bullet fired, added before the ammo splits the bullet into hits.
- Automatics' slow and extra damage taken count every hit, including each pellet and both Gemini hits.

No damage total changes here. Steel (120%), Silver (110%) and Mithril (140%) already do what the proposal gives them. Rockets and cells
keep today's bonuses.

Owner's words (2026-12-13):
- "Implement the custom ammo types and damages we discussed."
- "Mithril take back to 140%"
- "because the double shotgun fires 2 barrels it still needs to fire 2 slugs when you fire its main thing. Our pellet replacement
  effect needs to not replace the barrels, for example the quad shotgun never when firing all four barrels should fire less than 4
  projectiles even if its firing slugs. I'm saying don't accidentally combine projectiles from multiple barrels as a note."

Done when:
- Changing ammo while a projectile is in the air does not change that projectile, and every ammo's damage measures the same as before.
- The notes list every DRLA gun that takes shells or bullets: how many barrels fire per shot, whether it fires bullets or
  projectiles, and any gun the later cards must treat specially.
- Doom without Daggerfall is unchanged.

Links: `work/notes/20261213-ammo-types-proposal.md` (numbers), `work/notes/20261213-ammo-types-owner-words.md` (the whole talk, in order).

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
