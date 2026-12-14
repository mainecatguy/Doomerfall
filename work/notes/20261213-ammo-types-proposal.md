# Ammo types proposal: shells and bullets

2026-12-13. The effects are the owner's. **(owner)** marks what the owner set in words. The owner also went through the damage tables and
reviewed the flashes on every gun. Sounds, recoil and item text have had no answer yet. What is still open, and the cards:
`work/notes/20261213-ammo-and-flash-handover.md`.

Not covered: Silver's enemy bonus, and penalties for energy and rocket ammo. Both went to the Product Owner.
Cells and rockets keep today's bonuses until then.

## How the numbers work

- **Damage** is the total against one enemy when everything hits, compared with Regular ammo (100%).
- **The best ammo is the most expensive, but not in every situation (owner).** High-end ammo is meant to come down some, and a cheaper
  specialist may beat a dearer all-rounder at its one job.
- Extra value against groups (penetration, fragments) comes on top and is not counted in the total.
- The total replaces today's ammo bonus. Gun material, skills and attributes still multiply it as they do now.
- "Pellets" means what the player would really fire, including extra pellets from the Shotguns skill.

## Shells

| Ammo | Today | Proposed | What it does |
|---|---|---|---|
| Regular Shells | 100% | 100% | Normal buckshot |
| Steel Slugs | 120% | 120% | One slug per barrel **(owner)** carries that barrel's whole blast |
| Silver Shells | 110% | 110% | Normal buckshot **(owner)**, plus the enemy bonus still to be designed |
| Fine Buckshot (Moonstone) | 135% | 130% | Twice the pellets at 60% damage **(owner)**, with an 8% bonus. Smaller hit effect **(owner)** |
| Dwemer Centurion Slugs | 150% | 135% | Two slugs **(owner)** per barrel, 67.5% each. Noticeable recoil, very hot **(owner)** |
| Adamantium Penetrators | 160% | 120% **(owner)** | Half the pellets **(owner)** at 2.4x damage. Always passes into 1 more enemy **(owner)**, at full damage |
| Orichalcum Razor Buckshot | 170% | 155% | Buckshot that causes bleeding **(owner)**: 116% hit, then 39% over 5 seconds |
| Mithril Buckshot | 140% | 140% **(owner)** | Normal buckshot. Quiet, a tenth of the weight |
| Ebony Sand | 200% | 400% to 6 m, half at 18 m, 0% at 36 m | Ten grains per pellet **(owner)**, 40% each, over up to 4 times the normal hit area, capped **(owner)**. By far the shortest range of any shell **(owner)** |
| Daedric Shells | 200% | 300%: 150% hit, 150% burn **(owner)** | Buckshot that passes into 1 more enemy and sets enemies on fire **(owner)**. Burns over 3 seconds and stacks without limit, the same way as Energy Weapons **(owner)**. No fire trail for now **(owner)** |

**Barrels (owner):** never combine projectiles from several barrels. A Double Shotgun firing both barrels fires 2 Steel Slugs or 4
Centurion Slugs, and a Quad Shotgun never fires fewer than 4 projectiles. DRLA fires all barrels in one call (14 and 40 pellets), so
the number of calls does not show the number of barrels.

**Fewer pellets means a tighter spread (owner).** Fine Buckshot is the exception: it has more pellets but keeps the gun's normal
spread. Ebony Sand has its own spread, below.

Proposed: a flat number of degrees off the gun's spread in each direction, but never below a share of it. This helps normal shotguns a
lot and wide ones a little, so a slug from a very wide gun is still not perfect, as the owner wants.

| Shell | Taken off | Never below |
|---|---|---|
| Steel (one slug) | 5 degrees | 25% of the gun's spread |
| Dwemer (two slugs) | 4 degrees | 35% |
| Adamantium (half the pellets) | 2 degrees | 60% |

A Steel Slug then hits a zombieman at 24 m 99% of the time from a Shotgun and 39% from a double (simulated).

**Ebony Sand range:** two things limit it.

- **Spread (owner):** 4 times the normal hit area, so each gun's own spread is doubled in width and height. The added spread is never more
  than 4.5 degrees in either direction, so double shotguns are not ruined.
- **Damage falloff:** full to 6 m, half at 18 m, nothing at 36 m **(owner)**, in straight lines. A metre is 30 Doom units
  (`DoomerfallRules.UnitsPerMetre`).

Average sand damage that lands on a zombieman, as a share of a full Regular blast, aimed at the middle (simulated with DRLA's own
spreads, not measured in the game):

| Gun | Normal spread | With sand | 3 m | 6 m | 12 m | 18 m | 24 m | Break-even with today's Ebony shells |
|---|---|---|---|---|---|---|---|---|
| Hunting | 4 x 2 | 8 x 4 | 400% | 382% | 191% | 85% | 38% | 12 m |
| Combat, Assault | 4.5 x 1 | 9 x 2 | 400% | 365% | 174% | 83% | 42% | 11.5 m |
| Shotgun, Auto | 6.5 x 3 | 11 x 6 | 400% | 328% | 138% | 51% | 21% | 11.5 m |
| Double, Super | 12 x 7.5 | 16.5 x 12 | 376% | 231% | 62% | 20% | 8% | 10 m |

The owner asked for break-even at 18 m when sand did 700%. The later cuts moved it to 10-12 m. Ruled out: plain doubling (much worse on
doubles) and a flat 3.5 degrees on every gun (the owner: an overnerf on smaller guns). A gun with no vertical spread needs a little
added, or its sand would be a flat line. For scale, the E1M1 start room is 24.5 m from the player start to the far wall.

## Bullets

| Ammo | Today | Proposed | What it does |
|---|---|---|---|
| Regular Bullets | 100% | 100% | Normal |
| Steel Bullets | 120% | 120% | More damage, bigger flash **(owner)** |
| Silver Bullets | 110% | 110% | Normal, plus the enemy bonus still to be designed |
| Gemini Rounds (Moonstone) | 135% | 140% **(owner)** | Two bullets per round at 70% each. The second always gets an extra quarter of the Shotgun's spread **(owner)**. One flash, one sound |
| Dwemer Frag Rounds | 150% | 135% | 110% hit, a small blast **(owner)** for 25%, and 3 fragments **(owner)** behind for a third of the hit each |
| Adamantium Bullets | 160% | 120% **(owner)** | Passes into 1 more enemy **(owner)**, at full damage |
| Orichalcum Small Gauge | 170% | 185% | 5 small pellets of 37%, with the Shotgun's spread. About 136% lands at 12 m |
| Mithril Bullets | 140% | 140% **(owner)** | Normal. Quiet, a tenth of the weight |
| Ebony Black Powder | 200% | 340% per shot **(owner)**, 170% over time | Half the fire rate, passes into 1 more enemy **(owner)** |
| Daedric Bullets | 200% | 300%: 150% hit, 150% burn **(owner)** | Passes into 1 more enemy and sets enemies on fire **(owner)**. 3 fragments **(owner)** for a third of the hit each |

Adamantium's second enemy taking full damage is a reading of the owner's "true +1 pen"; just before that the owner had said 65%.

**Dwemer with Pistols 100:** the two effects add, so a hit makes 6 fragments instead of 3.

**Black Powder:** half speed needs double damage just to break even, so 170% over time means 340% per shot. It also uses
half as much ammo. Only firing slows down, not reloading.

## Rules these need

Rules 1 and 2 are the game designer's, from the existing skill rules (`gamedesign/decisions/20261213-ammo-types-triage.md`).

1. **Flat bonuses are not multiplied by extra hits.** The Pistols bonus counts once per shot and is always exactly 100. Automatics' +25
   and +7 count once per bullet fired, and are added before the ammo splits that bullet into several hits.
2. **Automatics' slow and extra damage taken** count on every hit, including each pellet and both Gemini hits.
3. **Speed-based perks use the gun's normal speed** with Black Powder. Pistols 75 rewards slow guns, so it would otherwise pay
   twice.
4. **Penetration adds up.** Adamantium's +1 goes on top of the +1 from Automatics 50 or Rifles 50.
5. **Bleeding does not affect bloodless enemies,** such as skeletons and machines.
6. **Small Gauge keeps the gun's own skill.** A pistol firing it still counts as a pistol.

## Flash

Every flash must look like something that could credibly be an explosion **(owner)**. The bullet's material is not its powder, so an
unusual colour needs to earn its place, but several ammos do have their own colour **(owner)**.

| Ammo | Size | Colour |
|---|---|---|
| Regular | 100% | Original red |
| Steel | 110% **(owner)** | Original red |
| Silver | 85% **(owner)** | Plasma shotgun blue **(owner)** |
| Moonstone | 65% **(owner)** | Red with a pinker edge **(owner)** |
| Dwemer | 130% | Dusty orange: orange, as muted as a steel-grey flash **(owner)** |
| Adamantium | 100% | Pale gold, two thirds of the way to white, with a thin lance of flame from its top centre **(owner)**. The lance is at most 6 px wide and 17 px tall (half the first version's height **(owner)**) |
| Orichalcum | 120% | Green heart, dark red edge, gold light on the gun **(owner)** |
| Mithril | 70% | Teal |
| Ebony | 140% | Violet. Black Powder adds heavy dark powder smoke |
| Daedric | 150% | Dark red with a darker edge. The edge is a bit brighter than in the first version **(owner)**; how much is on trial |

### Flash tags for single guns

The two size tags are each set on one gun and rescales that gun's flash sizes in a straight line. 100% stays 100%, and a gun without a tag keeps the sizes above.

- **MinFlashPercent (owner):** the smallest size this gun's flash can go. The smallest ammo (65% now) becomes this, and the sizes
  between it and 100% move up to fit. At 90: 65% becomes 90%, and 80% becomes about 94% (owner's example: "95% etc.").
- **MaxFlashPercent (owner):** the biggest size. The biggest ammo (150% now) becomes this, and the sizes between 100% and it come
  down to fit. At 120: 150% becomes 120%, and 125% becomes 110%.

Set so far **(owner)**, in `ammo_fx.FLASH_LIMITS`:

| Gun | Min | Max |
|---|---|---|
| RLTrigun | | 120 |
| RLAntiMaterielRifle | | 100 |
| RLAutocannon | | 125 |
| RLBulletstormChaingun | | 130 |
| RLBulletstormRifle | | 130 |
| RLBurstCannonChaingun | 80 | |
| RLDeathsGaze | | 125 |
| RLDemolitionAmmoHandcannon | | 130 |
| RLConquerorShotgun | | 130 |
| RLGatlingGun | | 120 |
| RLHeavyHuntingShotgun | | 125 |
| RLHighPowerHandcannon | | 125 |
| RLHighPowerVanguardRifle | | 130 |
| RLMarksmanRifle | | 100 |
| RLRCP90 | 100 | 100 |
| RLSpeedloaderPistol | | 120 |
| RLChaingun | 100 | 100 |
| RLDemolitionAmmoChaingun | 100 | 100 |
| RLQuadShotgun | 100 | |

- **UseLightColors (owner):** Orichalcum, Ebony and Daedric keep their colours but are as light as the gun's regular flash, not darker.
  On RLHighPowerMarksmanRifle, RLMarksmanRifle, RLAssaultRifleBattleRifle, RLSniperRifle, RLStealthRifle, RLStormCombatPistol,
  RLStormMarksmanPistol, RLStormPistol and RLHighPowerVanguardRifle.
- **Orichalcum in Mithril colours (owner):** on RLMarksmanRifle, RLAssaultRifleBattleRifle and RLSniperRifle, Orichalcum's flash takes
  Mithril's colours and keeps its own size. Only the flash changes, not the gun's material.
- **Drawn as Steel (owner):** on RLWidowmakerSMG, Dwemer, Adamantium, Orichalcum and Mithril have no colours of their own (owner: "use the
  steel or normal effect"). Steel was picked, so they are also Steel's size and Adamantium has no lance there.
- **No lance (owner):** Adamantium draws no lance on RLRCP90, only its pale gold colour.
- **Left out (owner):** the six plasmatic shrapnel shotguns are energy weapons, so their flash never changes: no colour, no size, no
  lance.
- **NotFlash (owner's idea):** an outline on one firing frame that is gun and hand, never flash. On one frame each of
  RLMysteriousMagnum and RLRCP90, and two each of RLGrammatonClericBeretta and RLStealthRifle (owner asked for that one).
  RLHighPowerCombatPistol's one firing frame too (owner: "handling this last mile as special cases rather than perfecting the algorithm"), and
  RLHuntingShotgun's second firing frame, which draws the gun larger than its other frames.
- **LitGun (owner's idea):** on RLGrammatonClericBeretta's last two firing frames the flash's red is painted into the gun and hand. The
  hint takes it off as light, so it changes colour with the ammo.
- **Swapped frame (owner, on trial):** RLJudgeOfTheDead's third firing frame, scattered embers, is drawn as its second frame with every
  ammo but Regular, 14 px further down. That is how far back DRLA's own third frame kicks, so it reads as recoil, not a lost frame.
- The review page shows every firing frame on the normal gun and on an Ebony gun, which stands for the dark metals **(owner)**.
- RLStealthRifle's white puffs (its second firing frame) are fine staying grey **(owner)**.

RLAntiFreakJackal's Daedric flash stays as it is **(owner)**.

## Sound

**Replaced (2026-12-13):** the owner set new numbers by ear. They are in `work/refinement/ammotypes-05-sounds-and-recoil.md`.

Every ammo sounds like a gunshot, on every shot **(owner)**. Proposed: always the gun's own shot, nothing layered on top. The knobs are volume, pitch (lower is also
slower) and a simple bass or treble change. The owner judges the result by ear.

| Ammo | Volume | Pitch | Bass or treble |
|---|---|---|---|
| Regular | Normal | 1.00 | Normal |
| Steel | Normal | 0.97 | Normal |
| Silver | Normal | 1.04 | Normal |
| Moonstone | Quiet **(owner)** | 1.08 | Less bass |
| Dwemer | Louder | 0.92 | A bit more bass |
| Adamantium | Normal | 1.05 | A bit more treble |
| Orichalcum | A bit louder | 0.95 | Normal |
| Mithril | Quiet **(owner)** | 1.05 | Less bass |
| Ebony Sand | Louder | 0.88 | More bass |
| Ebony Black Powder | Louder | 0.78, deeper and slower **(owner)** | Most bass **(owner)** |
| Daedric | Loud **(owner)** | 0.90 | More bass |

**Dwemer recoil:** the view kicks up about 2 degrees more than normal.

## Item descriptions

**Shells**

- **Steel Slugs:** "A single heavy slug carries the whole blast. Accurate at range. +20% damage."
- **Silver Shells:** "Silvered buckshot. +10% damage." Enemy bonus text to follow.
- **Fine Buckshot:** "Twice the pellets, each lighter. Quiet. 30% more damage in total."
- **Dwemer Centurion Slugs:** "Two slugs in one shell, loaded hot. Kicks hard. +35% damage."
- **Adamantium Penetrators:** "Half the pellets, each far deadlier. They punch through to the next enemy. +20% damage."
- **Orichalcum Razor Buckshot:** "Bladed shot that leaves its target bleeding for 5 seconds. +55% damage, bleeding included."
- **Mithril Buckshot:** "Nearly weightless and quiet, and it hits harder than it should. +40% damage."
- **Ebony Sand:** "A storm of black grit. Devastating up close, spent at long range. +300% damage at arm's length."
- **Daedric Shells:** "Tears through one enemy and into the next, and sets its targets alight. They burn for as much again. +50%
  damage before burning."

**Bullets**

- **Steel Bullets:** "Harder rounds with a bigger charge. +20% damage."
- **Silver Bullets:** "Silvered rounds. +10% damage." Enemy bonus text to follow.
- **Gemini Rounds:** "Two bullets in every round. Quiet. 40% more damage in total."
- **Dwemer Frag Rounds:** "Bursts on impact and throws fragments into whatever stands behind. +35% damage, blast included."
- **Adamantium Bullets:** "Passes through one enemy and into the next. +20% damage."
- **Orichalcum Small Gauge:** "Turns any bullet gun into a small shotgun. Wildly inaccurate. Up to +85% damage."
- **Mithril Bullets:** "A tenth of the weight, quiet, and stronger than steel. +40% damage."
- **Ebony Black Powder:** "Your gun fires half as fast. Each shot deals more than triple damage and passes through one enemy."
- **Daedric Bullets:** "Passes through one enemy, throws fragments and sets targets alight. They burn for as much again. +50% damage
  before burning."

## Risks to test

- **Ebony Sand:** ten times the pellets from a large shotgun at Shotguns 100 could be hundreds of hits in one shot. Fewer real
  hits, each worth several grains, with the sand drawn as an effect, would look and play the same.
- **Daedric burn:** it is the same burn as Energy Weapons' **(owner)**, so hitting a burning enemy with plasma at Energy 50+ sets off
  that burn as an explosion. That could be a fun combination or too strong.
- **Unusual guns:** some DRLA guns fire projectiles, or load bullets or shells in an odd way. Which ones need exceptions has not
  been checked.

## Sources

- Today's bonuses, prices and weights: `daggerfall-unity-master/Assets/Scripts/Doomerfall/DoomerfallAmmoTiers.cs`, `Tiers`.
- Skill effects (Pistols 100 fragments, Automatics 50 and Rifles 50 penetration): `manual.md` and
  `mods/doomerfall/src/zscript/DoomerfallPistols.zs`, `DoomerfallAutomatics.zs`, `DoomerfallRifles.zs`.
- Quiet Moonstone and Mithril (owner, 2026-11-24): `work/backlog/elven-ammo-quiet.md`.
