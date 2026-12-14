# Bullets: double hits, small gauge and black powder

Priority: critical
Feature: Ammo and ammo tiers
Order: 3
Summary: Moonstone Gemini Rounds, Orichalcum Small Gauge and Ebony Black Powder.

Draft, not approved. Model: opus. Lane: `ammotypes` 03, after `ammotypes` 01 and `projectiletag` 02.

Build the hits, damage, spread and fire rate in `work/notes/20261213-ammo-types-proposal.md`, "Bullets", following "Rules these need". Black Powder passing through enemies is in `ammotypes` 04.

Watch for one trap, found by reading the code and not tested: `CountShot` in `DoomerfallAutomatics.zs` restarts the Automatics burst
after more than 10 tics without a shot, even with the trigger held. At half speed, slower guns would get the burst bonus on every shot.
The manual says the burst restarts when you let go of the trigger.

The numbers are in `work/notes/20261213-ammo-types-proposal.md`. **(owner)** marks what the owner set in words. The rest is the flash-layers session's
proposal, which the owner saw as a table on 2026-12-13.

Owner's words (2026-12-13; "Elven" is now named Moonstone, "Orcish" Orichalcum):

> Elven Gemini Rounds: 2x hits on a single bullet (doesn't flash multiple times), smaller flash
> [...]
> Orcish Small Gauge: Converts the pistol ammo to a small shell, much less accurate, even more damage to compensate.
> Ebony Black Powder: Doubles the frame delay on any weapon firing it. GReatly increased damage on top of its innate damage. +1 Pen.

Further clarification (2026-12-13): "Black powder take to 340"

Done when:
- Gemini Rounds hit twice per bullet, use one round, and show one flash and one sound. Small Gauge fires small pellets from any
  bullet gun, and the gun keeps its own skill.
- Black Powder halves the firing speed of a pistol, a rifle and a chaingun (the notes give the measured rates) and does not slow
  reloading.
- The notes give the measured damage per shot and per second on one enemy at 6, 12, 18 and 24 m, next to the proposal's.

Links: `work/notes/20261213-ammo-types-proposal.md` (numbers), `work/notes/20261213-ammo-types-owner-words.md` (the whole talk, in order).

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
