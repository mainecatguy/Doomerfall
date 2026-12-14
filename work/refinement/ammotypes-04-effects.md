# Ammo that pierces, bleeds, burns and bursts

Priority: critical
Feature: Ammo and ammo tiers
Order: 4
Summary: penetration, bleeding, burning, and fragments, for shells and bullets.

Draft, not approved. Model: opus. Lane: `ammotypes` 04.

**Runs after:** `ammotypes` 02 and 03. **Waiting on:** the owner's answer on
`20261213-adamantium-second-enemy`.

Build one shared version of each effect, used by both shells and bullets. Daedric uses the game's existing burn, so plasma at Energy
Weapons 50 and up can set it off (`gamedesign/decisions/20261213-ammo-types-triage.md`).

| Ammo | Effects |
|---|---|
| Adamantium, both | passes into 1 more enemy |
| Ebony Black Powder (bullets) | passes into 1 more enemy |
| Orichalcum Shells | bleeding |
| Dwemer Bullets | small explosion, 3 fragments |
| Daedric Shells | passes into 1 more enemy, burning |
| Daedric Bullets | passes into 1 more enemy, burning, 3 fragments |

The numbers are in `work/notes/20261213-ammo-types-proposal.md`. **(owner)** marks what the owner set in words. The rest is the flash-layers session's
proposal, which the owner saw as a table on 2026-12-13.

Owner's words (2026-12-13; "Orcish" is now named Orichalcum). Shells:

> Daedric - hits for full shotgun blast, leaves a fire trail and causes burning for 100% of HP

Bullets:

> Dwemer Frag Ammo: Fragments (per Pistol Skill effect), additive to pistol skill effect if you have it though, small explosion
> Adamantium: +1 Pen
> [...]
> Ebony Black Powder: [...] +1 Pen.
> [...]
> Daedric: Penetrates and Fragments

Further clarification (2026-12-13, in order):
- "Orcish Razor Buckshot: Now buckshot, not slugs, causes bleeding"
- Asked whether "100% of HP" means the hit's damage or the enemy's health: "Damage of the hit lol"
- "Adamantium extra pen make 65% damage"
- "Daedric on both slugs and bullets should do more similar things... Let's rethink that... both should peentrate and set targets on
  fire... I do think 150/150 would be good numbers"
- "also I meant shells and buleltse I'm not saying make daedric shells a slug"
- "Adamantium take to 120% but it's true +1 pen on both as well."
- "For now disregard the claim that daedric shells 'leave a fire trail'. They only penetrate and cause burning as a damage over time
  for 100% of the damage. The damage over time duration will be the same as the Energy Weapons perks. We will do it the same way as they
  did."
- "Also burn stacks unlimitedly as Energy weapons"

Done when:
- Each ammo in the table does its effects, and its damage matches the proposal, measured on one enemy and on two in a line.
- Penetration and fragments add to what the skills already give (Automatics 50, Rifles 50, Pistols 100).
- Bloodless enemies, such as skeletons and machines, don't bleed.

Links: `work/notes/20261213-ammo-types-proposal.md` (numbers), `work/notes/20261213-ammo-types-owner-words.md` (the whole talk, in order).

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
