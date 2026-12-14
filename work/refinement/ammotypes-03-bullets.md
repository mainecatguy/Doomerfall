# Bullets: double hits, small gauge and black powder

Priority: critical
Feature: Ammo and ammo tiers
Order: 3
Summary: Moonstone Gemini Rounds, Orichalcum Small Gauge and Ebony Black Powder.

Draft, not approved. Model: opus. Lane: `ammotypes` 03.

**Runs after:** `ammotypes` 02. Both change how a gun fires its ammo.

100% is what the same gun does with Regular Bullets when everything hits. **Bold** was set by the owner; the rest is proposed.

## Build in this card

| Bullet | Total damage per shot | What one bullet becomes | Damage of each | Spread | Firing speed |
|---|---|---|---|---|---|
| Moonstone Gemini Rounds | 130% | **1 bullet that hits twice** | 65% of a normal bullet | The gun's own | Normal |
| Orichalcum Small Gauge | 185% | **A small shell:** 5 pellets | 37% of a normal bullet | **Much wider:** the Shotgun's, 6.5 degrees wide and 3 tall | Normal |
| Ebony Black Powder | **340%** | 1 bullet | **340%** of a normal bullet | The gun's own | **Half**, so 170% over time |

## Stay as they are, or come later

| Bullet | Total damage | |
|---|---|---|
| Regular, Steel, Silver, **Mithril** | 100%, 120%, 110%, **140%** | Normal bullets, same as today |
| Dwemer, Adamantium, Daedric | Keep today's bonus for now | Built in `ammotypes` 04 |

## Rules

- Each bullet still uses one round. Gemini Rounds show one flash and play one sound.
- A gun firing Small Gauge keeps its own skill: a pistol still counts as a pistol.
- Black Powder slows only firing, not reloading.
- Perks that depend on a gun's speed use its normal speed with Black Powder.
- Flat skill bonuses aren't multiplied by extra hits. The Pistols bonus counts once per shot and is always exactly 100. The Automatics +25
  and +7 count once per bullet, added before the bullet splits.
- The Automatics slow and extra damage taken count on every hit.
- These totals replace today's ammo bonus. Gun material, skills and attributes still multiply it as they do now.
- Black Powder passing through enemies is in `ammotypes` 04.

**A trap, found by reading the code and not tested:** `CountShot` in `DoomerfallAutomatics.zs` restarts the Automatics burst after more than 10
tics without a shot, even with the trigger held. At half speed, slower guns would get the burst bonus on every shot. The burst should
restart only when the player lets go of the trigger, as the manual says.

## Done when

- On one enemy with everything hitting, each bullet does its total damage per shot.
- Black Powder halves the firing speed of a pistol, a rifle and a chaingun. The notes give the measured speeds.
- Holding the trigger with Black Powder gives the Automatics burst bonus only once.

Links: `work/notes/20261213-ammo-types-proposal.md` (the full proposal), `work/notes/20261213-ammo-types-owner-words.md` (what the owner said).
