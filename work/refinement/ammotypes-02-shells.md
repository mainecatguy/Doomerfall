# Shells: slugs, fine buck and sand

Priority: critical
Feature: Ammo and ammo tiers
Order: 2
Summary: Steel Slugs, Dwemer Centurion Slugs, Moonstone Fine Buck, Adamantium Penetrators and Ebony Sand.

Draft, not approved. Model: opus. Lane: `ammotypes` 02.

**Runs after:** `ammotypes` 01 and `projectiletag` 02, both merged.

100% is what the same gun does with Regular Shells when everything hits. **Bold** was set by the owner; the rest is proposed.

## Build in this card

| Shell | Total damage | What each barrel fires | Damage of each | Spread |
|---|---|---|---|---|
| Steel Slugs | 120% | **1 slug** | 120% of the barrel's whole blast | Much tighter: 5 degrees less, but at least 25% of the gun's own |
| Dwemer Centurion Slugs | 135% | **2 slugs** | 67.5% of the barrel's whole blast | Tighter: 4 degrees less, but at least 35% |
| Moonstone Fine Buck | 130% | **Twice the pellets** | 65% of a normal pellet | **The gun's own** |
| Adamantium Penetrators | **120%** | **Half the pellets** | 240% of a normal pellet | A little tighter: 2 degrees less, but at least 60% |
| Ebony Sand | 400% up close | **10 grains for each pellet** | 40% of a normal pellet | **Twice as wide and twice as tall, adding at most 4.5 degrees to either** |

Spread changes apply to width and height separately.

**Ebony Sand loses damage with distance,** in straight lines between these points (30 Doom units to a metre):

| Distance | Up to 6 m | 12 m | 18 m | 24 m | 36 m |
|---|---|---|---|---|---|
| Damage per grain | **full** | 75% | **half** | 33% | **none** |

## Stay as they are, or come later

| Shell | Total damage | |
|---|---|---|
| Regular, Silver, **Mithril** | 100%, 110%, **140%** | Normal buckshot, same as today |
| Orichalcum, Daedric | Keep today's bonus for now | Built in `ammotypes` 04 |

## Rules

- **Never combine barrels.** A Double Shotgun firing both barrels fires 2 Steel Slugs or 4 Centurion Slugs. A Quad Shotgun firing all
  four never fires fewer than 4 projectiles. DRLA fires all the barrels in one call.
- Extra pellets from the Shotguns skill count as part of the blast.
- The total is what must come out right. If half the pellets isn't a whole number, round up and lower the damage of each to match.
- These totals replace today's ammo bonus. Gun material, skills and attributes still multiply it as they do now.
- A gun with no vertical spread needs a little added for Ebony Sand, or the sand is a flat line.
- Ebony Sand may use fewer real hits, each worth several grains, if it looks and plays the same. Ten times the pellets could
  otherwise be hundreds of hits per shot.
- Adamantium passing through enemies is in `ammotypes` 04.

## Done when

- On one enemy with everything hitting, each shell does its total damage, and Ebony Sand follows the distance table.
- A Shotgun, Double Shotgun and Quad Shotgun each fire the right number of projectiles per barrel with every shell above.
- Ebony Sand from the largest shotgun at Shotguns 100, fired into a crowd, causes no visible frame drop. The notes give the frame times.

Links: `work/notes/20261213-ammo-types-proposal.md` (simulated hit rates by gun and distance), `work/notes/20261213-ammo-types-owner-words.md`
(what the owner said).
