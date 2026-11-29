# Dungeon loot parity, part 1: DRLAX's map loot rates

Report only. No game code changed. Every item kind and tier is in [the full tables](20261128-maploot-tables.md).

## The short version

| per room | DRLAX on Doom E2 | Our dungeons today | Proposed (80%) |
|---|---|---|---|
| Guns | 0.20 | **none** | 0.16 (1 room in 6) |
| Weapon mod packs | 0.027 | none (only shops and beside monsters' guns) | 0.022 (1 in 45) |
| Health items (without +1 bonuses) | 0.40 | 0.36 | keep today's |
| Ammo, in small-pickup equivalents (a box = 5) | 1.12 | about 0.97 | keep today's |
| Powerups | 0.096 | 0.021 | 0.077 |
| DRLAX gizmos | about 0.010 (from code) | 0.036 | keep or lower, your call |

- **Guns and mod packs are the real gap.** Ammo and health are already close to the target.
- A **typical** dungeon at the proposed rate holds about **12 guns** (9 common, 2 to 3 exotic) and **1.7 mod packs**.
  A **very large** one holds about **22 guns** and **3 mod packs**.
- About a third of DRLAX's guns come out of **supply crates** (3 of 9.4 per map).
- **One choice to make first:** "80% per room and hallway" and "80% per floor area" differ. See point 4.

## How this was measured

- **Loads:** Doom E2M1 to E2M9 with DRLA Arsenal 1.1.5 and `drlax_1.2b.pk3`, Ultra-Violence, Marine, no monsters,
  stock settings. **42 to 43 loads of each map** (383 in all). After each load, every loose item was logged; then every
  supply crate was broken and what came out was logged too. Nothing from monsters is counted.
- **Code:** DRLA's spawner tables. They agree with the loads:

| Check | From code and the WAD | From loads |
|---|---|---|
| Stimpacks / medikits / health bonuses per map (DRLA keeps them 1:1) | 10.0 / 7.0 / 12.2 | 10 / 7.0 / 12 |
| 1 ammo box in 7 becomes a mod pack | 1.5 packs per map | 1.4 lying on the map |
| Armor bonus spawner usually gives nothing | 1.9 shards per map | 1.9 |
| Supply crates, rolled beside powerups | 1.8 per map | 1.9 |
| Guns from one crate | 1.60, 57% of them common | 1.63, 56% |

- **Not covered by the loads:** gizmos (they depend on how many maps you have played), and anything that needs DRLAX
  unlocks (familiars, demon statue). Other player classes were not loaded and may differ.

## 1. Kinds of loot, with rates on E2 (per map, average of nine)

"In crates" is inside supply crates. "Maps with any" is the chance one map has at least one.

| Kind | Tier | Lying | In crates | Total | Maps with any | Examples |
|---|---|---|---|---|---|---|
| Gun | common | 5.0 | 1.7 | 6.7 | 100% | Pistol, Shotgun, Rocket Launcher, Plasma Rifle, Chainsaw |
| Gun | exotic | 0.46 | 1.3 | 1.8 | 78% | Handcannon, Marksman Pistol, Blaster, Uzi |
| Gun | superior | 0.11 | 0 | 0.11 | 10% | PP7, Hunting Revolver, Vanguard Rifle |
| Gun | assembled | 0.07 | 0 | 0.07 | 6% | High Power BFG, Micro Launcher, Heavy Double Shotgun |
| Gun | unique | 0.008 | 0.021 | 0.029 | 3% | Jackhammer, Railgun, Marathon Shotguns |
| Gun | demonic, legendary | about 0.002 (code estimate) | 0 | about 0.002 | none seen | Unmaker, BFG Infinity, Longhorn |
| Mod pack | basic | 1.2 | 0.19 | 1.4 | 66% | Power, Bulk, Agility, Technical |
| Mod pack | exotic | 0.16 | 0.02 | 0.18 | 17% | Sniper, Onyx, Firestorm, Nano |
| Mod pack | armor | 0.06 | 0.06 | 0.12 | 12% | Armor Mod |
| Armor | common | 1.6 | 0.01 | 1.6 | 83% | Green, Blue, Red Armor |
| Armor | exotic, assembled | 0.55 | 0.02 | 0.58 | about 25% each | Medical, Tower Shield, Fireproof Blue |
| Armor | unique | 0.05 | 0.01 | 0.06 | 6% | Malek's Armor, Blazing Phoenix |
| Armor | demonic, legendary | 0.026 | 0 | 0.026 | 1% to 2% | Necro, Angelic |
| Armor shard | | 1.9 | 0 | 1.9 | 67% | Armor Bonus |
| Boots | common | 0.93 | 0.01 | 0.94 | 53% | Steel, Protective, Plasteel |
| Boots | exotic, assembled | 0.30 | 0.03 | 0.33 | 10% to 20% | Gothic, Shockwave, Grappling |
| Boots | unique, demonic | 0.003 | 0.018 | 0.021 | 2% | Leonidas Boots, Demonic Boots |
| Health | +1 bonus | 12 | 0 | 12 | 78% | Health Bonus |
| Health | stimpack | 10 | 0 | 10 | 78% | |
| Health | medikit | 7.0 | 0.04 | 7.0 | 90% | |
| Ammo | small | 17 | 0 | 17 | 78% | Clip 10, Shells 4, Rocket 1, Cell 20 |
| Ammo | box | 9.2 | 0.23 | 9.4 | 98% | Clip 50, Shells 20, Rockets 5, Cells 100 |
| Powerup | each fixed by the map | 4.3 | 0 | 4.3 | | Soulsphere 1.0, Invisibility 1.0, Berserk 0.7, Rad Suit 0.67, Visor 0.44, Invulnerability 0.22 |
| Backpack | common, special | 0.90 | 0.04 | 0.94 | 64%, 18% | Backpack; Combat, Specialist, Scrounger |
| Phase device | | 0.92 | 0 | 0.92 | 20% to 30% each | Normal, Homing, Recall, Experimental |
| Map item | | 0.79 | 0.39 | 1.18 | | Computer Map, Tracking Map, Blueprint Computer |
| Skull | | 0.029 | 0.003 | 0.03 | 3% | Hatred, Blood, Fire |
| Supply crate (container) | | 1.9 | - | 1.9 | 85% | |
| Gizmo | | about 0.4 a map over a campaign (code) | | | | Recycler, Reviser, Extractor, Dimensional Box, Tome of Sins, Skull Shrine |
| DRLAX item | | 0.13 | 0.08 | 0.21 | 1% to 6% each | Smoke Bomb, Radar Device, Cursed Dagger, weapon kits |

"Special" armor and boots (set pieces, from crates) are counted under their base item's tier.

## 2. Rates per room and per major hallway

**How rooms and hallways are counted (one script, the same for both games, `tools/loot_survey/rooms.py`).**
Each map becomes a grid of walkable spots 24 units apart; ledges over 24 units and doors split it.

- **Room:** open floor at least 72 units from every wall, ledge or door. A big hall counts as several rooms, one per
  roughly 230 x 230 units of open floor. This is the rule our dungeon pickups already use.
- **Major hallway:** other floor, clear of rooms, whose longest walk is at least 768 units (about 25 m). It counts once
  per 1024 units of length.
- **Elsewhere:** closets, alcoves, short passages.

E2M8 (the boss arena) is left out: its one floor would count as 161 rooms. That leaves **333 rooms and 73 hallways**,
about 42 rooms and 9 hallways a map.

DRLAX puts almost **half** of its loot "elsewhere". We have no count of such places for our dungeons, so that loot is
**added to the room rate** below.

| Kind | DRLAX per room | DRLAX per hallway |
|---|---|---|
| Gun, common | 0.15 (1 in 7) | 0.10 (1 in 10) |
| Gun, exotic | 0.040 (1 in 25) | 0.025 (1 in 40) |
| Gun, superior + assembled | 0.005 (1 in 230) | 0.002 (1 in 520) |
| Gun, unique and up | 0.0006 (1 in 1600) | 0.0003 (1 in 3100) |
| Mod pack, basic | 0.022 (1 in 45) | 0.016 (1 in 63) |
| Mod pack, exotic | 0.0034 (1 in 300) | 0.0022 (1 in 450) |
| Armor (all tiers) | 0.055 | 0.012 |
| Armor shard | 0.031 | 0.095 |
| Boots (all tiers) | 0.023 | 0.051 |
| Health bonus / stimpack / medikit | 0.22 / 0.23 / 0.17 | 0.52 / 0.21 / 0.11 |
| Ammo small / box | 0.37 / 0.15 | 0.36 / 0.13 |
| Powerups (all) | 0.096 | 0.028 |
| Backpacks | 0.019 | 0.028 |
| Phase devices | 0.022 | 0.015 |
| Map items | 0.024 | 0.035 |
| Supply crates | 0.043 (1 in 23) | 0.017 (1 in 60) |

## 3. What our dungeons place today

| What | How it is placed | Per room | Typical dungeon (44 rooms) | DRLAX per room |
|---|---|---|---|---|
| Health | stimpacks only | 0.36 | about 16 | 0.40 (stimpack + medikit) |
| Clips | small only | 0.39 | about 17 | ammo is 0.52 items, |
| Shells | small only | 0.38 | about 17 | 1.12 small equivalents |
| Rockets | small only | 0.16 | about 7 | |
| Cells | small only | 0.039 | about 2 | |
| Powerups | about 2% of spots | 0.021 | about 1 | 0.096 |
| Gizmo kits | about 2% of spots | 0.036 | about 1.6 | about 0.010 |
| Guns on the floor | not placed | 0 | 0 | 0.20 |
| Weapon mod packs on the floor | not placed | 0 | 0 | 0.027 |
| Mod packs beside monsters' guns | about 1 per 25 guns dropped | (follows kills) | | not map loot |
| Luck drops | per monster death, Luck / 2 percent (25% at Luck 50), ammo only | (follows kills) | | not map loot |
| Daggerfall treasure piles | Daggerfall's markers and tables | 0.34 piles | 15 piles | |
| Corridors | no pickups | 0 | | DRLAX does use hallways |
| Houses and shops | no pickups (your decision) | 0 | | |

The per-room numbers are averages over 60 dungeons spread through the game. A single dungeon leans (some are full of
shells).

**Treasure piles** hold Daggerfall items, not guns: turning Daggerfall weapon rolls into Doom guns is still in the
backlog (`doom-weapons-in-weapon-loot.md`). Weapon rolls per pile are small: 0.05 in strongholds, prisons and crypts,
0.10 in caves and mines, 0.64 in giant strongholds and spider or scorpion nests (armor rolls are about the same; magic
item rolls are not counted). So a typical stronghold holds about **one** Daggerfall weapon in all its piles. Even when
the backlog item replaces 80% of them, piles will give far fewer guns than DRLAX. Each pile also has a 2% gizmo roll
and the lockpick rule.

## 4. Proposed rates for parity

### Dungeon sizes used

| | E2 map (average) | Privateer's Hold | Typical (median) | Very large (95th percentile) |
|---|---|---|---|---|
| Rooms | 42 | 40 | 44 | 98 |
| Major hallways | 9 | 25 | 47 | 67 |
| Walkable floor, million sq units | 6.0 | 7.2 | 12 | 19 |

Sampled dungeons run from 3 to 112 rooms.

### Rates (80% of DRLAX) and what a dungeon would hold

| Kind | Per room | Per hallway | Typical | Very large | Typical, if 80% by floor area | Very large, by area |
|---|---|---|---|---|---|---|
| Gun, common | 0.12 | 0.08 | 9 | 17 | 12 | 19 |
| Gun, exotic | 0.032 | 0.020 | 2.3 | 4.5 | 3.1 | 4.9 |
| Gun, superior + assembled | 0.003 | 0.002 | 0.22 (1 dungeon in 5) | 0.44 | 0.32 | 0.51 |
| Gun, unique | 0.0005 | 0.0002 | 0.03 (1 in 30) | 0.07 (1 in 15) | 0.05 | 0.08 |
| Gun, demonic or legendary | about 1/15 of the unique rate, on top (code estimate) | | about 1 dungeon in 400 | about 1 in 200 | | |
| Mod pack, basic | 0.018 | 0.013 | 1.4 | 2.6 | 1.8 | 2.8 |
| Mod pack, exotic | 0.003 | 0.002 | 0.20 | 0.38 | 0.26 | 0.41 |
| Health stimpack | 0.18 | 0.16 | 16 | 29 | 18 | 29 |
| Health medikit | 0.13 | 0.09 | 10 | 19 | 13 | 20 |
| Health bonus | 0.17 | 0.42 | 27 | 45 | 23 | 36 |
| Ammo small | 0.29 | 0.29 | 26 | 48 | 31 | 48 |
| Ammo box | 0.12 | 0.10 | 10 | 18 | 12 | 19 |
| Powerups | 0.077 | 0.022 | 4.4 | 9 | | |
| Supply crates, if built | 0.034 | 0.013 | 2.1 | 4.3 | 3.2 | 5.0 |
| Phase devices | 0.017 | 0.012 | 1.3 | 2.5 | | |
| Backpacks | 0.015 | 0.022 | 1.7 | 3.0 | | |
| Armor / shards / boots (if ever usable) | 0.044 / 0.025 / 0.018 | 0.010 / 0.076 / 0.041 | 2.4 / 4.6 / 2.7 | 5.0 / 7.5 / 4.5 | | |

Gun and pack numbers **include what DRLAX puts in crates**. If crates are built, do not add those guns again on the
floor: about a third of the gun budget goes into crates.

**Rooms-and-hallways or floor area?** Our dungeons have far more hallway than E2 and about twice the floor. Counting
rooms and hallways, a typical dungeon gets about 1.3 times an E2 map's guns from 2 times the floor. Counting floor
area at 80%, it gets about 1.6 times. The first is what you asked for ("per room, per major hallway"); in floor terms
it is about 60% of DRLAX's density. If "never much below 80%" means density, use the area columns (about a third more
guns in a typical dungeon, a tenth more in a very large one).

### Suggested picks

1. **Guns:** the table's per-room and per-hallway rates, added as new spots, so nothing now placed is crowded out.
2. **Mod packs:** the table's rates.
3. **Health and ammo:** keep today's count (already about at parity). Optionally turn some spots into medikits and ammo
   boxes, keeping the same healing and ammo totals. Today's health is stimpacks only, so it heals less than DRLAX's
   (about 3.6 points of Doom healing per room against DRLAX's full 6.6).
4. **Powerups:** today 0.02 per room against a target of 0.077. Your 2% share was a deliberate choice, so this is
   yours to change or keep.
5. **Everything else:** decide kind by kind from point 5.

## 5. What would have to be built, and what does not carry over

**Needed for any new kind**

- New spot types in the dungeon converter, chosen from **fixed seeds**. The exact item must be picked there or from
  the spot's ID: DRLA's own random spawners use Doom's live dice, so placing them would give different loot each load.
- Spots added **on top of** today's (gamedesign "Adding things to random pools"), with the dungeon's identity leaning
  which items appear, spikes and rare caches, and no change to material odds.
- Spots in hallways (today's rule places nothing there).
- Taken items stay gone (the current taken-pickup record should cover new spots; needs testing).

| Kind | To build | Carries over? |
|---|---|---|
| Guns | Tier lists; a seeded Daggerfall material per gun (area level odds); pickup with Use into inventory; an equivalent for each non-DRLA gun set | Yes. Biggest piece of work. 12 guns a dungeon also adds sellable value (a common gun is worth a fifth of its Daggerfall weapon), so check the economy |
| Mod packs | Spot type | Yes. The items already exist. Armor-only packs do nothing until armor can be worn |
| Ammo boxes, medikits | Spot type; ammo tiers apply to boxes | Yes |
| Health bonus (+1) | Spot type | Needs a check against Daggerfall HP (not tested here) |
| Powerups | Change the share; Rad Suit spot if wanted | Yes (Rad Suit is not in our list today) |
| Supply crates | A breakable container that stays broken across saves and visits, with seeded contents and its own drop list (DRLA's includes jokes, set pieces and nested crates) | Possible. Simpler: no crates, and put their share of guns and packs on the floor |
| Armor, boots, shards | Nothing until the armor design (`drla-armor-role.md`) | **No.** Doom armor and boots cannot be worn |
| Backpacks | A design: what a backpack means when Daggerfall owns carrying and ammo | **Not as is** |
| Phase devices | A design: teleporting inside Daggerfall dungeons, inventory item, exits | **Needs a design** |
| Computer map, tracking map | - | **No.** Doom's automap is never shown on Daggerfall maps |
| Blueprint computer | Depends on "DRLA recipes as Daggerfall rewards" (backlog) | Later |
| Skulls | Check how they work with Daggerfall-style corpses; the Skull Shrine kit needs them | Probably; not tested |
| Gizmos | Already placed, at about 3 to 4 times DRLAX's campaign rate | Yes. The battery quest machine is not one of ours |
| DRLAX items (kits, daggers, smoke bombs) | Item support one by one; several only suit one class | Mostly not without design |
| Dead marine bodies with gear (DRLAX) | Not recommended: marine corpses in Daggerfall | Their items are already in the counts above |

## Limits of these numbers

- E2's rare tiers are rare: unique guns were seen about 11 times in 383 loads, demonic and legendary guns never. Treat
  those two rows as rough.
- Powerups on E2 are placed by the map's author, so their rate says "what E2 has", not a DRLA rule.
- The room and hallway rule is a judgment. A different rule changes per-room rates, but the floor-area columns do not
  depend on it.
- Monster drops are excluded, as asked. Our dungeons also get gear from kills, which DRLAX's map rates do not include.
