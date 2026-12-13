# Ammo types proposal: shells and bullets

Draft for the owner, 2026-12-13. Not approved. The effects are the owner's. The numbers, sounds, sizes, colours and
descriptions are suggestions unless marked **(owner)**.

Not covered: Silver's enemy bonus, and penalties for energy and rocket ammo. Both went to the Product Owner.
Cells and rockets keep today's bonuses until then.

## How the numbers work

- **Damage** is the total against one enemy when everything hits, compared with Regular ammo (100%).
- Each tier beats the one below it on that total. Silver is the exception, because its strength is its enemy bonus. Ebony Sand is
  the other: it beats even Daedric up close and loses to everything at range.
- Extra value against groups (penetration, fragments) comes on top and is not counted in the total.
- The total replaces today's ammo bonus. Gun material, skills and attributes still multiply it as they do now.
- "Pellets" means what the player would really fire, including extra pellets from the Shotguns skill.

## Shells

| Ammo | Today | New total | What it does |
|---|---|---|---|
| Regular Shells | 100% | 100% | Normal buckshot |
| Steel Slugs | 120% | 120% | All pellets become one accurate slug |
| Silver Shells | 110% | 110% | Normal buckshot, plus the enemy bonus still to be designed |
| Moonstone Fine Buck | 135% | 138% | Twice the pellets at 60% damage **(owner)**, with a +15% bonus. Smaller hit effect |
| Dwemer Centurion Slugs | 150% | 150% | Two slugs, 75% each. Heavy recoil, very hot |
| Adamantium Penetrators | 160% | 160% | Half the pellets **(owner)** at 3.2x damage. Each has a 50% chance to pass into one more enemy at full damage |
| Orichalcum Razor Slugs | 170% | 220% **(owner)** | One slug at 165%, then bleeding for a third of the hit over 5 seconds |
| Mithril Buckshot | 140% | 280% | Normal buckshot, simply strong. Quiet, a tenth of the weight |
| Ebony Sand | 200% | 700% up to 6 m, 350% at 18 m, 0% at 36 m, for grains that hit **(owner)** | Ten grains per pellet **(owner)**, 70% each, over up to 4 times the normal hit area, capped for wide guns **(owner)**. By far the shortest range of any shell **(owner)** |
| Daedric Shells | 200% | 420% | The full blast lands as one hit at 210%, leaves a fire trail, then burns for the same damage again over 3 seconds |

**Fewer pellets means a tighter spread (owner).** Moonstone Fine Buck is the exception: it has more pellets but keeps the gun's normal
spread. Ebony Sand has its own spread, below.

Suggested formula: spread = the gun's spread x the square root of (new pellet count / normal pellet count). Share of shots that hit a
zombieman, aimed at the middle (simulated, not measured in the game):

| Load | Shotgun (7 pellets), 12 m / 18 m / 24 m | Double Shotgun (14 pellets), 12 m / 18 m / 24 m |
|---|---|---|
| Buckshot | 73% / 54% / 40% | 38% / 20% / 12% |
| Penetrators (half the pellets) | 87% / 67% / 54% | 59% / 35% / 22% |
| Two slugs | 99% / 84% / 70% | 91% / 71% / 55% |
| One slug | 100% / 98% / 87% | 99% / 88% / 74% |

**Ebony Sand range (owner):** two things limit it.

- **Spread:** 4 times the normal hit area, so each gun's own spread is doubled in width and height. The added spread is never more
  than 4.5 degrees in either direction, so double shotguns are not ruined.
- **Damage falloff:** 700% to 6 m, half at 18 m, nothing at 36 m, in straight lines. A metre is 30 Doom units
  (`DoomerfallRules.UnitsPerMetre`).

Average sand damage that lands on a zombieman, as a share of a full Regular blast, aimed at the middle (simulated with DRLA's own
spreads, not measured in the game):

| Gun | Normal spread | With sand | 3 m | 6 m | 12 m | 18 m | 24 m | Break-even with today's Ebony shells |
|---|---|---|---|---|---|---|---|---|
| Hunting | 4 x 2 | 8 x 4 | 700% | 669% | 334% | 150% | 67% | 18 m |
| Combat, Assault | 4.5 x 1 | 9 x 2 | 700% | 639% | 305% | 145% | 75% | 18.5 m |
| Shotgun, Auto | 6.5 x 3 | 11 x 6 | 700% | 574% | 242% | 90% | 37% | 16.5 m |
| Double, Super | 12 x 7.5 | 16.5 x 12 | 659% | 404% | 110% | 36% | 14% | 17 m |

The owner's target is break-even at 18 m. Bigger enemies catch more sand. Ruled out: plain doubling (a double lands 266% at 6 m and
breaks even at 10.5 m) and a flat 3.5 degrees on every gun (the owner: an overnerf on smaller guns). A gun with no vertical spread
needs a little added, or its sand would be a flat line. For scale, the E1M1 start room is 24.5 m from the player start to the far wall.

## Bullets

| Ammo | Today | New total | What it does |
|---|---|---|---|
| Regular Bullets | 100% | 100% | Normal |
| Steel Bullets | 120% | 120% | More damage, bigger flash |
| Silver Bullets | 110% | 110% | Normal, plus the enemy bonus still to be designed |
| Moonstone Gemini Rounds | 135% | 136% | Each bullet hits twice at 68%. One flash, one sound |
| Dwemer Frag Rounds | 150% | 150% | 120% hit, a small blast for 25% of the hit (the target included), and 3 fragments behind for a third of the hit each |
| Adamantium Bullets | 160% | 160% | Passes into one more enemy at full damage |
| Orichalcum Small Gauge | 170% | 230% if all hit, about 170% in practice | Fires 5 small pellets in a wide spread |
| Mithril Bullets | 140% | 220% | Normal, simply strong. Quiet, a tenth of the weight |
| Ebony Black Powder | 200% | 500% per shot, 250% over time | The gun fires at half speed. Passes into one more enemy |
| Daedric Bullets | 200% | 280% | Passes into one more enemy, and 3 fragments for a third of the hit each |

**Dwemer with Pistols 100:** the two effects add, so a hit makes 6 fragments instead of 3.

**Black Powder:** half speed needs double damage just to break even, so 250% over time means 500% per shot. It also uses
half as much ammo. Only firing slows down, not reloading.

## What changed from today's bonuses

- **Unchanged:** Regular, Steel, Silver, Dwemer, Adamantium.
- **Nearly unchanged:** Moonstone, and Orichalcum bullets.
- **Orichalcum shells** go to 220% and **Ebony shells** to 700% up close, with up to 4 times the hit area (owner, 2026-12-13).
- **Mithril goes up a lot** (+40% to +180% for shells, +120% for bullets). The owner called the first draft's 185% and 175% very
  underpowered. It now sits between Orichalcum and Ebony, as its price does.
- **Daedric goes up to stay on top:** 420% for shells and 280% for bullets. **Ebony bullets** go up to stay above Mithril.
- **Prices and weights:** no change proposed.

## Rules these need

1. **Flat bonuses count once per shot.** Examples are the Pistols 100-damage bonus and Automatics' +25. Otherwise Gemini Rounds,
   Small Gauge and Ebony Sand would multiply them.
2. **Effects that stack per hit** (Automatics' slow and its extra damage taken) also count once per shot, for the same reason.
3. **Speed-based perks use the gun's normal speed** with Black Powder. Pistols 75 rewards slow guns, so it would otherwise pay
   twice.
4. **Penetration adds up.** Adamantium's +1 goes on top of the +1 from Automatics 50 or Rifles 50.
5. **Bleeding does not affect bloodless enemies,** such as skeletons and machines.
6. **Small Gauge keeps the gun's own skill.** A pistol firing it still counts as a pistol.

## Flash, colour and sound

Pitch 1.00 is the gun's normal sound. Lower is deeper and slower.

| Ammo | Flash size | Flash colour | Pitch | Other sound |
|---|---|---|---|---|
| Regular | 100% | Original red | 1.00 | |
| Steel | 110% **(owner)** | Original red | 0.97 | |
| Silver | 85% **(owner)** | Plasma shotgun blue **(owner)** | 1.05 | |
| Moonstone | 65% **(owner)** | Red with a pinker edge **(owner)** | 1.10 | Quieter |
| Dwemer | 130% | Amber, hotter core | 0.90 | Punchier |
| Adamantium | 110% | White-hot | 1.06 | Sharper |
| Orichalcum | 120% | Green | 0.94 | |
| Mithril | 70% | Teal | 1.08 | Quieter |
| Ebony | 140% | Violet, dark smoky edge, extra gun smoke | 0.75 | A low boom underneath |
| Daedric | 150% | Dark red, near-black edge, white core | 0.88 | A short rush of fire |

Changed from the first colour proposal: Dwemer is bigger because it is the hot one. Adamantium is smaller and tighter because it
is a precise round. Ebony is bigger and smokier to suit black powder. Daedric grew to stay the largest.

- **Black powder's bass:** the engine can lower the pitch while playing, which also slows the sound. Extra bass would come from
  one shared low boom played underneath, so each gun does not need its own new sound.
- **Dwemer heat:** once the weapon heat feature exists, Dwemer ammo could heat the gun faster.
- **Dwemer recoil:** the view kicks up about twice as far, with a small push backward.

## Item descriptions

**Shells**

- **Steel Slugs:** "A single heavy slug carries the whole blast. Accurate at range. +20% damage."
- **Silver Shells:** "Silvered buckshot. +10% damage." Enemy bonus text to follow.
- **Moonstone Fine Buck:** "Twice the pellets, each lighter. Quiet. 38% more damage in total."
- **Dwemer Centurion Slugs:** "Two slugs in one shell, loaded hot. Kicks hard. +50% damage."
- **Adamantium Penetrators:** "Half the pellets, each far deadlier. Half of them punch through to the next enemy. +60% damage."
- **Orichalcum Razor Slugs:** "A bladed slug that leaves its target bleeding for 5 seconds. +120% damage, bleeding included."
- **Mithril Buckshot:** "Nearly weightless and quiet, and it hits far harder than it should. +180% damage."
- **Ebony Sand:** "A storm of black grit. Devastating up close, spent at long range. +600% damage at arm's length."
- **Daedric Shells:** "The whole blast strikes as one and leaves a trail of fire. The target burns for as much again. +110% damage
  before burning."

**Bullets**

- **Steel Bullets:** "Harder rounds with a bigger charge. +20% damage."
- **Silver Bullets:** "Silvered rounds. +10% damage." Enemy bonus text to follow.
- **Moonstone Gemini Rounds:** "Each bullet splits in flight and strikes twice. Quiet. 36% more damage in total."
- **Dwemer Frag Rounds:** "Bursts on impact and throws fragments into whatever stands behind. +50% damage, blast included."
- **Adamantium Bullets:** "Passes through one enemy and into the next. +60% damage."
- **Orichalcum Small Gauge:** "Turns any bullet gun into a small shotgun. Wildly inaccurate. Up to +130% damage."
- **Mithril Bullets:** "A tenth of the weight, quiet, and far stronger than steel. +120% damage."
- **Ebony Black Powder:** "Your gun fires half as fast. Each shot deals five times the damage and passes through one enemy."
- **Daedric Bullets:** "Passes through one enemy and throws fragments from every hit. +180% damage."

## Questions for the owner

1. **Daedric Shells, "burning for 100% of HP":** is that 100% of the damage the hit did, or 100% of the enemy's own health? The
   numbers above use the hit's damage. If it is the enemy's health, one shell eventually kills anything, bosses included.
2. **Orcish Razor Slugs:** one slug, or pellets that cause bleeding? The numbers above use one slug.
3. **Dwemer Centurion Slugs:** do the two slugs share the blast, or does each carry a full one? The numbers above share it. Two
   full slugs would double the total to about 300%.

## Risks to test

- **Ebony Sand:** ten times the pellets from a large shotgun at Shotguns 100 could be hundreds of hits in one shot. Fewer real
  hits, each worth several grains, with the sand drawn as an effect, would look and play the same.
- **Daedric burn:** if it uses the same burn as Energy Weapons, hitting a burning enemy with plasma at Energy 50+ would set off
  that burn as an explosion. That could be a fun combination or too strong.
- **Unusual guns:** some DRLA guns fire projectiles, or load bullets or shells in an odd way. Which ones need exceptions has not
  been checked.

## Sources

- Today's bonuses, prices and weights: `daggerfall-unity-master/Assets/Scripts/Doomerfall/DoomerfallAmmoTiers.cs`, `Tiers`.
- Skill effects (Pistols 100 fragments, Automatics 50 and Rifles 50 penetration): `manual.md` and
  `mods/doomerfall/src/zscript/DoomerfallPistols.zs`, `DoomerfallAutomatics.zs`, `DoomerfallRifles.zs`.
- Quiet Moonstone and Mithril (owner, 2026-11-24): `work/backlog/elven-ammo-quiet.md`.
