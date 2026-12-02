<!-- Read-only copy of work/notes/20261128-maploot-report.md from branch agent/maploot-20261128-203334, for the owner to read before merge. Delete after merge. -->
# Dungeon loot parity, part 1: DRLAX's map loot rates

Report only. No game code changed. Rates for every kind and tier are in [the full tables](20261128-maploot-tables.md);
every item that can appear is in [the item list](20261128-maploot-items.md).

## The short version

| per room | DRLAX on Doom E2 | Our dungeons today | Proposed (80%) |
|---|---|---|---|
| Guns | 0.20 | **none** | 0.16 (1 room in 6) |
| Weapon mod packs | 0.028 | none (only shops and beside monsters' guns) | 0.023 (1 in 44) |
| Health items (without +1 bonuses) | 0.40 | 0.36 | 0.31, plus 0.26 per hallway |
| Ammo, in small-pickup equivalents (a box = 5) | 1.12 | about 0.97 | 0.89, plus about 0.8 per hallway |
| Powerups | 0.097 | 0.021 | 0.078 |
| DRLAX gizmos | 0.006 loaded, 0.010 over a campaign (point 1) | 0.043 (spots and treasure piles) | keep or lower, your call |

- **Guns and mod packs are missing altogether. Health and ammo are well short too:** we place nothing in hallways,
  and a typical dungeon has more major hallways (47) than rooms (44).

| Whole dungeon, averages | Today | Proposed (80%) | Today is | DRLAX full rate |
|---|---|---|---|---|
| **Typical:** health items | 16 | 26 | 61% of proposed | 32 |
| Typical: healing points (stimpack 10, medikit 25) | 160 | 405 | 40% | 510 |
| Typical: ammo, small equivalents | 43 | 75 | 57% | 94 |
| **Very large:** health items | 35 | 48 | 73% | 60 |
| Very large: healing points | 350 | 765 | 46% | 960 |
| Very large: ammo, small equivalents | 95 | 138 | 69% | 172 |

Healing points are Doom's item values; health bonuses (+1 each, about 27 typical and 45 very large) are not counted.
What to add is in "Suggested picks".

**Kill drops change the ammo picture (point 3).** The table above is floor pickups only. Luck drops, at Luck 50 with
every monster killed in an area level 1 dungeon, add about 20 ammo equivalents to a typical dungeon (43 becomes 63, so
57% of proposed becomes 84%) and 30 to a very large one (95 becomes 125, 69% becomes 91%). At area level 30 they add
hundreds. DRLAX's map rates exclude monster drops, so whether to count ours is your call.

- A **typical** dungeon at the proposed rate holds about **12 guns** (9 common, 2 to 3 exotic) and **1.8 mod packs**.
  A **very large** one holds about **22 guns** and **3.4 mod packs**.
- About a third of DRLAX's guns come out of **supply crates** (3 of 9.4 per map).
- **One choice to make first:** "80% per room and hallway" and "80% per floor area" differ. See point 4.

## How this was measured

- **Loads:** Doom E2M1 to E2M9 with DRLA Arsenal 1.1.5 and `drlax_1.2b.pk3`, Ultra-Violence, Marine, no monsters,
  stock settings. **49 loads of each map** (441 in all). After each load, every loose item was logged; then every
  supply crate was broken and what came out was logged too. Nothing from monsters is counted.
- **Code:** DRLA's spawner tables. They agree with the loads:

| Check | From code and the WAD | From loads |
|---|---|---|
| Stimpacks / medikits / health bonuses per map (DRLA keeps them 1:1) | 10.0 / 7.0 / 12.2 | 10 / 7.0 / 12 |
| 1 ammo box in 7 becomes a mod pack | 1.5 packs per map | 1.4 lying on the map |
| Armor bonus spawner usually gives nothing | 1.9 shards per map | 1.9 |
| Supply crates, rolled beside powerups | 1.8 per map | 1.9 |
| Guns from one crate | 1.60, 57% of them common | 1.62, 55% |

- **Only partly covered by the loads:** gizmos. Each load is a new game, so it only shows the first map's gizmo
  (point 1). Anything that needs DRLAX unlocks (familiars, demon statue) never appears. Other player classes were
  not loaded and may differ.

## 1. Kinds of loot, with rates on E2 (per map, average of nine)

"In crates" is inside supply crates. "Maps with any" is the chance one map has at least one.

| Kind | Tier | Lying | In crates | Total | Maps with any | Examples |
|---|---|---|---|---|---|---|
| Gun | common | 5.0 | 1.7 | 6.7 | 100% | Pistol, Shotgun, Rocket Launcher, Plasma Rifle, Chainsaw |
| Gun | exotic | 0.48 | 1.3 | 1.8 | 79% | Handcannon, Marksman Pistol, Blaster, Uzi |
| Gun | superior | 0.11 | 0 | 0.11 | 11% | PP7, Hunting Revolver, Vanguard Rifle |
| Gun | assembled | 0.063 | 0 | 0.063 | 6% | High Power BFG, Micro Launcher, Heavy Double Shotgun |
| Gun | unique | 0.011 | 0.025 | 0.036 | 4% | Jackhammer, Railgun, Marathon Shotguns |
| Gun | demonic, legendary | 0.002 seen, about 0.003 from code | 0 | about 0.003 | 1 load in 441 | Longhorn (the one seen); Unmaker, BFG Infinity |
| Mod pack | basic | 1.2 | 0.20 | 1.4 | 66% | Power, Bulk, Agility, Technical |
| Mod pack | exotic | 0.17 | 0.03 | 0.19 | 18% | Sniper, Onyx, Firestorm, Nano |
| Mod pack | armor | 0.07 | 0.06 | 0.14 | 13% | Armor Mod |
| Armor | common | 1.6 | 0.01 | 1.6 | 83% | Green, Blue, Red Armor |
| Armor | exotic, assembled, O-mod | 0.56 | 0.03 | 0.58 | 25% to 28% | Medical, Tower Shield, Fireproof Blue |
| Armor | unique | 0.05 | 0.007 | 0.06 | 6% | Malek's Armor, Blazing Phoenix |
| Armor | demonic, legendary | 0.031 | 0 | 0.031 | 1% to 2% | Necro, Angelic |
| Armor shard | | 1.9 | 0 | 1.9 | 67% | Armor Bonus |
| Boots | common | 0.92 | 0.01 | 0.93 | 53% | Steel, Protective, Plasteel |
| Boots | exotic, assembled | 0.29 | 0.03 | 0.32 | 9% to 20% | Gothic, Shockwave, Grappling |
| Boots | unique, demonic | 0.007 | 0.016 | 0.022 | 2% | Leonidas Boots, Demonic Boots |
| Health | +1 bonus | 12 | 0 | 12 | 78% | Health Bonus |
| Health | stimpack | 10 | 0 | 10 | 78% | |
| Health | medikit | 7.0 | 0.04 | 7.0 | 90% | |
| Ammo | small | 17 | 0 | 17 | 78% | Clip 10, Shells 4, Rocket 1, Cell 20 |
| Ammo | box | 9.1 | 0.24 | 9.4 | 98% | Clip 50, Shells 20, Rockets 5, Cells 100 |
| Powerup | each fixed by the map | 4.3 | 0 | 4.3 | | Soulsphere 1.0, Invisibility 1.0, Berserk 0.7, Rad Suit 0.67, Visor 0.44, Invulnerability 0.22 |
| Backpack | common, special | 0.91 | 0.04 | 0.95 | 64%, 18% | Backpack; Combat, Specialist, Scrounger |
| Phase device | | 0.92 | 0 | 0.92 | 1% (experimental) to 32% each | Normal, Homing, Recall, Experimental |
| Map item | | 0.79 | 0.41 | 1.20 | | Computer Map, Tracking Map, Blueprint Computer |
| Skull | | 0.027 | 0.002 | 0.029 | 3% | Hatred, Blood, Fire |
| Supply crate (container) | | 1.9 | - | 1.9 | 85% | |
| Gizmo | first map of a game (loads) | 0.27 | 0.004 | 0.27 | about 25% | Dimensional Box 0.12; Battery 0.048, Tome of Sins 0.039, Skull Shrine 0.029, Appraiser 0.027 |
| Gizmo | over a campaign (code) | | | about 0.4 | | the above, plus Recycler, Reviser, Extractor, familiar deployer |
| DRLAX item | | 0.15 | 0.08 | 0.23 | 1% to 6% each | Smoke Bomb, Radar Device, Cursed Dagger, weapon kits |

"Special" armor and boots (set pieces, from crates) are counted under their base item's tier. Every possible item of
each kind and tier, with how often each was seen, is in [the item list](20261128-maploot-items.md).

**Gizmos, loads against code.** DRLAX puts the first machine of a game on one of its first four maps, then one every 2
or 3 maps. Each load is a new game, so a load holds one a quarter of the time (code 0.25, loads 0.27), and only from the
first machine set: the Dimensional Box or one quest machine. A campaign averages about 0.4 a map (code only), and later
machines include the Recycler, Reviser and Extractor. **The campaign figure is the one to compare with our dungeons.**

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
| Gun, superior + assembled | 0.004 (1 in 230) | 0.002 (1 in 600) |
| Gun, unique and up | 0.0009 (1 in 1100) | 0.0003 (1 in 3600) |
| Mod pack, basic | 0.022 (1 in 45) | 0.017 (1 in 60) |
| Mod pack, exotic | 0.0034 (1 in 290) | 0.0025 (1 in 400) |
| Mod pack, armor | 0.0024 (1 in 420) | 0.0022 (1 in 450) |
| Armor (all tiers) | 0.056 | 0.012 |
| Armor shard | 0.031 | 0.093 |
| Boots (all tiers) | 0.023 | 0.050 |
| Health bonus / stimpack / medikit | 0.22 / 0.23 / 0.17 | 0.52 / 0.21 / 0.11 |
| Ammo small / box | 0.37 / 0.15 | 0.36 / 0.12 |
| Powerups (all) | 0.097 | 0.028 |
| Backpacks | 0.020 | 0.028 |
| Phase devices | 0.021 | 0.016 |
| Map items | 0.024 | 0.035 |
| Supply crates | 0.043 (1 in 23) | 0.016 (1 in 62) |
| Gizmos, first map of a game (loads) | 0.006 | 0.001 |
| Gizmos, over a campaign (code; no room or hallway split) | 0.010 | - |

## 3. What our dungeons place today

Typical dungeon = 44 rooms and 47 major hallways. We place **nothing in hallways**.

| What | How it is placed | Today per room | Today per hallway | DRLAX per room | DRLAX per hallway | Typical dungeon today | Typical at 80% of DRLAX |
|---|---|---|---|---|---|---|---|
| Health items | stimpacks only | 0.36 | 0 | 0.40 (stimpack + medikit) | 0.32 | about 16 | 26 |
| Ammo items | small only: clips 0.39, shells 0.38, rockets 0.16, cells 0.039 | 0.97 | 0 | 0.52 (small + box) | 0.48 | about 43 | 36 |
| Ammo, small equivalents | a box = 5 | 0.97 | 0 | 1.12 | about 0.96 | about 43 | 75 |
| Powerups | about 2% of spots | 0.021 | 0 | 0.097 | 0.028 | about 1 | 4.4 |
| Gizmo kits | about 2% of spots, plus a 2% roll per treasure pile | 0.043 (spots 0.036, piles 0.007) | 0 | 0.006 loaded, 0.010 campaign | 0.001 loaded | about 1.9 (very large 4.1) | 0.33 (campaign) |
| **Kill drop:** Luck ammo, small equivalents (Luck 50, level 1, all killed) | 25% per death, half a small pickup | 0.45 | (follows monsters) | not map loot (1.12 from the floor) | about 0.96 from the floor | about 20 (very large 30) | 75 from the floor |
| **Kill drop:** mod packs beside monsters' guns | 1 per 25 guns dropped | at most 0.15 (see below) | (follows monsters) | 0.028 from the floor | 0.021 from the floor | at most 6 (very large 10) | 1.8 from the floor |
| Guns on the floor | not placed | 0 | 0 | 0.20 | 0.13 | 0 | 12 |
| Weapon mod packs on the floor | not placed | 0 | 0 | 0.028 | 0.021 | 0 | 1.8 |

**Kill drops: how they were estimated.** Monster counts come from one measured dungeon, Privateer's Hold (42 encounter
markers; 91 monsters at area level 1, 2,040 at level 30; `work/notes`, encounter runs), scaled by each size's marker
count. Other armies will differ, so treat these as rough.

| Luck 50, every monster killed | Typical, level 1 | Very large, level 1 | Typical, level 30 | Very large, level 30 |
|---|---|---|---|---|
| Encounter markers (converter) | 74 | 110 | 74 | 110 |
| Monsters | about 160 | about 240 | about 3,600 | about 5,300 |
| Luck drops (25% of deaths) | 40 | 60 | 900 | 1,300 |
| Ammo, small equivalents (half each) | 20 | 30 | 450 | 660 |
| Drops per room | 0.9 | 0.6 | 20 | 14 |
| Ammo equivalents per room | 0.45 | 0.31 | 10 | 7 |
| Floor ammo today, without drops (proposed) | 43 (75) | 95 (138) | 43 (75) | 95 (138) |
| Floor ammo plus Luck drops | 63 | 125 | about 490 | about 760 |

The drop chance is Luck / 2 percent, so Luck 100 doubles these and Luck 0 gives none. Tier ammo does not change counts.

- **Mod packs beside monsters' guns:** packs = guns dropped / 25. **The number of guns dropped could not be
  estimated:** it depends on which monsters each army buys and on each monster's own drop rolls, and no run has counted
  it. If every monster dropped a gun, level 1 would give at most 6 packs in a typical dungeon (0.15 per room) and 10 in
  a very large one. If a share *s* of monsters drop one, multiply by *s*; matching the 1.8 floor packs proposed takes
  about 28% of a typical level 1 dungeon's monsters. To measure it: kill everything in a sample of converted dungeons
  at a few area levels and count the dropped guns and packs in the debug log.
- **Daggerfall treasure piles:** Daggerfall's markers and tables; 0.34 per room, 15 in a typical dungeon.
- **Houses and shops:** no pickups (your decision).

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
| Gun, superior + assembled | 0.003 | 0.001 | 0.22 (1 dungeon in 5) | 0.43 | 0.33 | 0.50 |
| Gun, unique | 0.0007 | 0.0002 | 0.04 (1 in 25) | 0.08 (1 in 12) | 0.06 | 0.10 |
| Gun, demonic or legendary | about 1/11 of the unique rate, on top (code estimate; the one sighting alone gives 1 in 500 and 1 in 200) | | about 1 dungeon in 300 | about 1 in 140 | | |
| Mod pack, basic | 0.018 | 0.013 | 1.4 | 2.7 | 1.8 | 2.8 |
| Mod pack, exotic | 0.003 | 0.002 | 0.21 | 0.40 | 0.27 | 0.43 |
| Mod pack, armor | 0.002 | 0.002 | 0.17 | 0.31 | 0.20 | 0.31 |
| Health stimpack | 0.18 | 0.16 | 16 | 29 | 18 | 29 |
| Health medikit | 0.13 | 0.09 | 10 | 19 | 13 | 20 |
| Health bonus | 0.17 | 0.42 | 27 | 45 | 23 | 36 |
| Ammo small | 0.29 | 0.29 | 26 | 48 | 31 | 48 |
| Ammo box | 0.12 | 0.10 | 10 | 18 | 12 | 19 |
| Powerups | 0.078 | 0.022 | 4.4 | 9 | | |
| Gizmos, 80% of the campaign rate (we place about 1.9 / 4.1 today) | 0.008 | - | 0.33 | 0.74 | | |
| Gizmos, 80% of the first-map loads | 0.005 | 0.001 | 0.27 | 0.56 | | |
| Supply crates, if built | 0.035 | 0.013 | 2.1 | 4.3 | 3.2 | 5.0 |
| Phase devices | 0.017 | 0.013 | 1.3 | 2.5 | | |
| Backpacks | 0.016 | 0.022 | 1.7 | 3.0 | | |
| Armor / shards / boots (if ever usable) | 0.045 / 0.025 / 0.018 | 0.010 / 0.075 / 0.040 | 2.4 / 4.6 / 2.7 | 5.1 / 7.4 / 4.5 | | |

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
3. **Health and ammo:** keep today's room pickups and add to them.
   - **Medikits:** 0.13 per room and 0.09 per hallway. Typical: 10 added, giving 26 health items and about 410
     healing points (target 26 and 405). Very large: 19 added, giving 54 items and about 825 points (target 48 and
     765, so slightly over).
   - **Hallway ammo:** 0.29 small pickups and 0.10 boxes per hallway. Typical: about 37 small equivalents added,
     giving 80 (target 75). Very large: about 53 added, giving 148 (target 138). These are floor counts only: with
     Luck drops on top (Luck 50, level 1) they reach about 100 and 178, so add less if you count kill drops.
   - Health bonuses (0.17 per room, 0.42 per hallway) are extra, once checked against Daggerfall HP.
4. **Powerups:** today 0.02 per room against a target of 0.078. Your 2% share was a deliberate choice, so this is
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
| Gizmos | Already placed, at about 4 times DRLAX's campaign rate (7 times the first-map loads), counting spots and treasure piles | Yes. The battery quest machine is not one of ours |
| DRLAX items (kits, daggers, smoke bombs) | Item support one by one; several only suit one class | Mostly not without design |
| Dead marine bodies with gear (DRLAX) | Not recommended: marine corpses in Daggerfall | Their items are already in the counts above |

## Limits of these numbers

- E2's rare tiers are rare: in 441 loads, unique guns were seen about 16 times (lying or in crates), one legendary gun
  once (a Longhorn) and no demonic gun. The code expects about 1.4 demonic or legendary guns in that many loads, so the
  two agree, but treat those rows as rough.
- Powerups on E2 are placed by the map's author, so their rate says "what E2 has", not a DRLA rule.
- The room and hallway rule is a judgment. A different rule changes per-room rates, but the floor-area columns do not
  depend on it.
- Monster drops are excluded, as asked. Our dungeons also get gear from kills, which DRLAX's map rates do not include.
