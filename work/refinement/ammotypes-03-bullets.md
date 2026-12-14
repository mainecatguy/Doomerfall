# Bullets: Gemini Rounds, Small Gauge and Black Powder

Priority: critical
Feature: Ammo and ammo tiers
Order: 3
Summary: Gemini Rounds (Moonstone), Orichalcum Small Gauge and Ebony Black Powder.

Draft, not approved. Model: opus. Lane: `ammotypes` 03.

**Runs after:** `ammotypes` 01. It can run at the same time as `ammotypes` 02.

100% is what the same gun does with Regular Bullets when everything hits. **Bold** was set by the owner; the rest is proposed.

## Build in this card

| Bullet | Total damage per shot | What one round fires | Damage of each | Spread | Firing speed |
|---|---|---|---|---|---|
| Gemini Rounds (Moonstone) | **140%** | **2 bullets** | **70%** of a normal bullet | First bullet: the gun's own. Second bullet: **the gun's own plus a quarter of the Shotgun's**, so 1.625 degrees wider and 0.75 taller, always | Normal |
| Orichalcum Small Gauge | 185% | **A small shell:** 5 pellets | 37% of a normal bullet | **Much wider:** the Shotgun's, 6.5 degrees wide and 3 tall | Normal |
| Ebony Black Powder | **340%** | 1 bullet | **340%** of a normal bullet | The gun's own | **Half**, so 170% over time |

## Stay as they are, or come later

| Bullet | Total damage | |
|---|---|---|
| Regular, Steel, Silver, **Mithril** | 100%, 120%, 110%, **140%** | Normal bullets, same as today. Silver's new hit effect is in `ammotypes` 06 |
| Dwemer, Adamantium, Daedric | Keep today's bonus for now | Built in `ammotypes` 04 |

## Rules

- Each shot uses the same ammo as today. Gemini's two bullets come from one round, with one flash and one sound.
- A gun firing Small Gauge keeps its own skill: a pistol still counts as a pistol.
- Black Powder slows only firing, not reloading.
- Perks that depend on a gun's speed use its normal speed with Black Powder.
- Flat skill bonuses aren't multiplied by extra hits. The Pistols bonus counts once per shot and is always exactly 100. The Automatics +25
  and +7 count once per round fired: Gemini's two bullets share one bonus, and so do Small Gauge's five pellets.
- The Automatics slow and extra damage taken count on every hit.
- These totals replace today's ammo bonus. Gun material, skills and attributes still multiply it as they do now.
- Black Powder passing through enemies is in `ammotypes` 04.

**Out of scope:** the Automatics burst bonus has a bug: `CountShot` in `DoomerfallAutomatics.zs` can restart the burst while the trigger is held, which
Black Powder's slower firing makes more noticeable. Don't worry about it or fix it here. `burstreset` 01 fixes it. The bonus itself still
applies as it does now.

## Owner's clarifications (2026-12-13)

> "1 bullet that hits twice" on gemini rounds we mangled a bit somewhere. 2 rounds come out of the gun. 2 actual bullets. Add 1/4 of the spread of the shotgun to the second bullet, actually and raise the total damage to 140% (70% per shot). This spread is always added to the extra bullet.

> Ebony Black Powder, if this proves very problematic to do, especially to do cleanly, report back and we can take a separate task to refinement.

> Silver Bullets we do need to note graphically we're replacing the bullet hit effect but maybe this comes later as separate task.

## Done when

- On one enemy with everything hitting, each bullet does its total damage per shot.
- Black Powder halves the firing speed of a pistol, a rifle and a chaingun. The notes give the measured speeds.
- Gemini Rounds fire two bullets that can hit two different enemies, and use no more ammo than Regular Bullets.

Links: `work/notes/20261213-ammo-types-proposal.md` (the full proposal), `work/notes/20261213-ammo-types-owner-words.md` (what the owner said).
