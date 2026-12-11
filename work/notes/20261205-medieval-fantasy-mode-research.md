# No Guns mode: medieval and magical arsenal and bestiary research (2026-12-05)

Read-only research. No design decisions. Builds on `work/notes/20261204-fantasy-weapon-inventory.md` (local inventory of Walpurgis, Brutal Hexen, Schism, DRLA melee).

## 0. Honesty about evidence

Web access was poor. forum.zdoom.org (both WebFetch and curl) and moddb.com (HTTP 403) could not be read. Most ZDoom/ModDB facts below come from **search-result snippets only (inferred, not verified from the page)**. Pages I actually read are marked **[read]**. Everything else is **[snippet]** or **[inferred]**. Nothing was downloaded, and I did not look at any mod's license text. Treat every license statement as "unknown, ask the author".

Verified in-session **[read]**:
- Vox Arcana, GMOTA, Versatile Factions, Broadsword Jim, Herexen (itch.io pages)
- Realm667 repository index page
- The Realm667 GitHub org page

## 1. Existing mods

### 1.1 Player weapon / class mods (fantasy)

| Mod | What it is | Size / cohesion | Standalone? | Link | Status |
|---|---|---|---|---|---|
| Walpurgis | 4 Hexen-style classes, 24 weapons, upgrade system | Large, cohesive, no guns. Per our local read, weapons are class-locked, with custom mana, ACS/ZScript HUD and an upgrade system | Poor (see inventory note). Weapon DECORATE is portable | https://forum.zdoom.org/ (thread not fetched); [snippet] ModDB: https://www.moddb.com/ | Latest GZDoom only [snippet] |
| Brutal Hexen | 3 classes, 19 weapons | Large, heavy ACS | Poor | local inventory | beta |
| Tempered Arms | "A weapon mod for Hexen", v1.6.2, ZScript-only now, frost shards, remade axe animations [snippet] | Unknown size. Hexen weapon replacements (fighter/cleric/mage) | Probably needs Hexen classes [inferred] | https://forum.zdoom.org/viewtopic.php?p=1184981 (could not be read) | Active-ish |
| HexArcana 3.0 | Fantasy class overhaul for Doom/Hexen/Heretic, built on Hexen Class Rework (stamina melee) [snippet] | Mid | Own classes; Doom-compatible [snippet] | https://www.moddb.com/downloads/hexarcana-30 | GZDoom only [snippet] |
| Hexen Class Rework (DEAD_FiSH) | Stamina-costing melee for Fighter/Cleric [snippet] | Small | Hexen classes | https://www.moddb.com/downloads/hexen-class-rework-v10 | |
| Heretical Doom (+ Heretical Doom Monsters) | Doom-based fantasy RPG-shooter; crossbow, staves; "swift, overpowered, ruthless" [snippet] | Medium | Runs on Doom II; has its own monsters pack [snippet] | search: forum.zdoom.org Heretical Doom thread; see https://forum.zdoom.org/viewtopic.php?p=919663 | Active [snippet] |
| Herexen | Heretic+Hexen weapons and monsters (centaurs, wendigos, dark bishops, iron liches, Korax) into Doom; you play Baratus (fighter). **[read]** | Unknown count | Doom-compatible, no stated class lock. Not guaranteed standalone | https://tdrr.itch.io/herexen | No license stated |
| Romero's Heresy II | Heretic/Doom replacer with new weapons incl. icy crossbow [snippet] | Small-mid | Doom-based | https://www.moddb.com/mods/romeros-heresy-ii | tested LZDoom/GZDoom [snippet] |
| Heretweak | Light Heretic weapon overhaul (staff, crossbow) [snippet] | Small | Heretic | https://lumenoth.itch.io/heretweak | |
| Heretic RPG (HRPG), War of the Sidhe, Shamino Bloody Heretic, Bitter Heretic, Wrath of Cronos | Heretic overhauls; Sidhe adds stamina melee [snippet] | Mid | Heretic-bound | https://www.moddb.com/addons/war-of-sidhe-03 , https://forum.zdoom.org/viewtopic.php?p=1189781 , https://forum.zdoom.org/viewtopic.php?p=1233095 , https://forum.zdoom.org/viewtopic.php?p=1250697 | |
| Vox Arcana | 1920s occult Doom mod: pickaxe, pistol, shotguns, tommygun plus snake coil/staff, arcane artifact, arcane book **[read]** | 9 weapons | Doom-compatible; no license stated | https://dr-cosmobyte.itch.io/vox-arcana | Guns, so only 4 magic items are relevant |
| GMOTA | Fantasy arcade beat-em-up for Doom 2; melee (sword meter, hammer, mourning star), limited-use subweapons from chests; ~20 monsters; 3 playable characters **[read]** | 41 MB | Doom 2; author warns against combining with custom monster mods; has guns (thunderbuss, rockets) for Doomslayer | https://combine-kegan.itch.io/gmota | No license stated. Not "No AI" content we can use |
| Broadsword Jim | Seven melee-oriented, anachronistic weapons with strong alt-fire **[read]** | 9 MB | Works on GZDoom 4.10 | https://lumenoth.itch.io/broadsword-jim | Terms: modify for personal/non-commercial use; ask permission before publicly releasing modified material; credit. Theme is silly, not Elder Scrolls |
| Doom Darkfall | "Doom: The Dark Ages" style melee, chainshield [snippet] | Small | Doom 1/2 | https://www.moddb.com/mods/doom-darkfall | Not Elder Scrolls tone |
| Demonsteele | Melee-centered Doom overhaul (katana etc.) [snippet] | | | search only | Sci-fi/anime tone |

**Takeaway**: there is **no plug-and-play DRLA equivalent for fantasy**. Nothing found combines (a) hundreds of weapons, (b) rarity tiers and mod packs, (c) bows plus melee plus staves, (d) no class lock. The Heretic/Hexen-family overhauls give about 20 to 30 weapons each and overlap heavily (the same Quietus, Timon's Axe, Mace of Contrition appear in many).

### 1.2 Monster packs usable for fantasy

| Mod | Contents | Notes | Link |
|---|---|---|---|
| Legion of Bones 1.05 | Skeleton/ghost replacements for Doom and Doom II cast [snippet] | Good for undead. Broadsword Jim's author recommends it as a monster partner **[read]** | https://forum.zdoom.org/viewtopic.php?p=1114625 |
| Skeletal Doom 1.12d | Skeleton monster mod [snippet, title only] | Unverified content | https://forum.zdoom.org/viewtopic.php?p=1261500 |
| Legion (HoD monster mod) | Large Doom monster mod, update 4.5 [snippet] | Horror/demon more than fantasy | https://forum.zdoom.org/viewtopic.php?p=1249889 |
| Hexen Shuffler | Replaces Hexen non-boss enemies with random Hexen, Heretic and Realm667 enemies; about 60 enemies [snippet] | Targets Hexen maps; spawner approach is reusable in principle | https://forum.zdoom.org/viewtopic.php?p=1100874 |
| Fantasy Monsters for Heretic | Randomizer; optional Shadowcaster, Hexen, Witchaven, D&D monsters [snippet] | Heretic IWAD | https://www.moddb.com/downloads/fantasy-monsters-for-heretic |
| HeXeReTiC Fantasy | Randomizer, Heretic IWAD only [snippet] | | https://www.moddb.com/addons/hexeretic-fantasy |
| The Raven's Craze | Heretic monster pack, later Hexen [snippet] | Not Doom-based | https://forum.zdoom.org/viewtopic.php?p=1252279 |
| Heretical Doom Monsters | Fantasy monsters on the Doom actor set [snippet] | Best lead for Doom-slot fantasy monsters | see Heretical Doom thread above |
| Realms of the Haunting Monsters for Doom 2 | Monster pack [snippet] | Gothic horror | https://www.moddb.com/mods/realms-of-the-haunting-monsters-for-doom-2/downloads |
| HXRTC Project | Doom-only, will not work with Heretic/Hexen [snippet] | Content unknown | https://www.moddb.com/addons/hxrtc-project-by-hexereticdoom/ |
| Samsara Monster Mixer | Mixes Doom/Heretic/Hexen monsters into other games [snippet] | | https://forum.zdoom.org/viewtopic.php?p=767009 |
| Versatile Factions | Doom 2 randomizer: faction themes (dwarf builders, etc.), mostly whimsical **[read]** | Wrong tone | https://fesh.itch.io/versatilefactions |
| Walpurgis/Brutal Hexen monster files | Rewire Hexen/Heretic spawns | Local | local |
| DRLA Monsters (already in use) | Thousands of variants, tier-based | The model to imitate. Demon/sci-fi theme | local |

Gap: I found **no packaged orc/goblin/daedra/lizardfolk/animal pack at slaughter scale**. The closest candidates are the Heretic/Hexen roster (gargoyles, golems, centaurs, ettins, wendigos, liches, serpents, weredragons, undead knights, imps), Realm667 bestiary entries (Undead Warrior and others), Shadowcaster/Witchaven/D&D sets in the Fantasy Monsters pack, and skeletons from Legion of Bones. Daggerfall's bestiary (rats, imps, spriggans, giant bats, grizzly bears, sabertooths, spiders, orcs, centaurs, werewolves, nymphs, ghosts, wraiths, gargoyles, liches, daedra, dragonlings, golems, dreugh, lamias, fire/ice atronachs, vampires, skeletons, zombies) is **only partly covered**. Orcs/goblins, animals and humanoid warriors are the clearest holes.

### 1.3 Resource sources

- **Realm667 repository** **[read]**: https://www.realm667.com/repository . Categories: Armory (Doom-style and Heretic/Hexen-style, 18 entries in the visible excerpt), Beastiary (Doom, Heretic/Hexen, other style), Prop-Stop, Texture-Stock. The page states no license. Each entry lists credits. Mirror: https://joomla4.realm667.com/repository . Notable: Impaler Gauntlet, Undead Warrior, Scepter of the Unrest. Conflicts between resources are warned about. A GitHub org exists: https://github.com/Realm667 (WolfenDoom: "NOT ALLOWED to use material" **[read]**; Re-Releases, HPack = "Mod project for Heretic and GZDoom", no listed license).
- Oblige/Realm667: https://github.com/stoffelkopf/Realm667-Oblige is a proof that someone imported many Realm667 monsters and weapons into one mod [snippet].
- Zandronum/ZDoom wiki on Realm667: https://www.zdoom.org/wiki/Realm_667 (not read).
- Zero thought I had to confirm: no search turned up a dedicated bow pack. A Hexen-style bow is only found in Walpurgis (Ichival) and in crossbows from Heretic lineage. For throwing weapons the realistic sources are Walpurgis/Hexen flechette flasks and thrown alt-fires.
- idgames, itch.io GZDoom + "fantasy" tag (https://itch.io/game-mods/newest/tag-fantasy/tag-gzdoom) is the one listing I surfaced; I did not browse it in depth.
- Other things I could not search: Doomworld forum threads (doomworld.com/forum/post/2103273, 2106873 came up for fantasy weapons; unread).

## 2. Strategies

Common facts: no mod found is large enough to fill what DRLA provides (hundreds of weapons). So all strategies are some blend of "curate" plus "generate variety ourselves". Variety through our own **affix/modifier system** is the cheap multiplier, because Daggerfall already has materials, enchantments and condition (Daggerfall is itself an affix game).

### A. One big existing mod (Walpurgis, Brutal Hexen, HexArcana, Heretical Doom)
- For: finished, tested, no integration of mixed styles. Walpurgis has 24 coherent no-gun weapons.
- Against: class locks and ACS/ZScript HUD and upgrade systems. Variety is 20 to 30 weapons, not DRLA scale. No rarity tiers. Latest-GZDoom-only compatibility. Plus players will quickly meet duplicates from the same lineage.
- Effort: medium (strip class locks, mana, HUD). Risk: medium. Variety: low.

### B. Stitch several mods together
- Extract weapon DECORATE/ZScript from Walpurgis, Brutal Hexen, Schism non-gun, Tempered Arms, Heretical Doom, Realm667 armory into one Doomerfall "fantasy arsenal" with our own base class, mana-to-ammo mapping and rarity.
- For: gets to ~100 weapons (41 melee, ~24 staves, plus new).
- Against: lots of duplicate flavor (several Quietuses), inconsistent balance, inconsistent art style, sprite and sound name conflicts, and permission/credit tracking for each author (no licenses stated, so each author is a separate ask). Every weapon needs ForbiddenTo stripped and its ACS replaced. Highest manual effort per weapon, and the output is only as balanced as our tuning.
- Effort: high. Risk: medium-high (licensing and cohesion). Variety: medium.

### C. Re-theme DRLA itself
- DRLA already has the rarity, mod-pack, assembly and unique-weapon systems the owner likes. Keep the systems and swap content: gun base types become bows, crossbows, staves, wands, thrown flasks, with sprites replaced; "ammo" becomes arrows, bolts, mana, charges; mods become enchantments, strings, arrowheads.
- For: closest to plug-and-play behavior; exercises the DRLA logic we already integrate; large variety by structure.
- Against: DRLA's guns are mechanically gun-shaped (reload, burst, ammo pools, hitscan and projectile timings). Bows as a different fire model are workable (charge, draw), but you need hundreds of new sprites. Art is the real cost, and **there is almost no existing medieval art for DRLA's frame sets**. DRLA's modpack and unique systems are tangled. Strongly depends on license position of DRLA (owner decision).
- Effort: very high. Risk: high. Variety: high.

### D. Build our own arsenal from resources (Realm667, Heretic/Hexen sprites, our own art) with affix generation
- Define ~10 to 15 base archetypes per skill (see 3) plus a procedural affix and material layer that mirrors Daggerfall (iron to daedric, enchants).
- For: no class locks, no ACS tangles, uniform balance, easy to map Daggerfall damage/condition/skills. Daggerfall already supplies the base list (dagger, tanto, shortsword... long bow, arrows) which maps exactly to Daggerfall inventory with no translation problem.
- Against: all art and balance is ours. Visual variety is limited by sprites (recolors and size variations help).
- Effort: high but incremental (ship 20, add more). Risk: medium. Variety: scales with the affix system.

### E. Hybrid: C/D's skeleton + B's best content as "uniques/artifacts" (my recommendation, see 5)
- Generic Daggerfall-style weapons (D) cover the whole item table. Hand-picked extractions from Walpurgis (Ichival, Vorpal Axe, flasks), Brutal Hexen (crossbow, staves, razors) and Schism (melee, crossbow) are used as **unique/artifact tier**, like DRLA exotics and uniques.
- This also solves "variety" honestly: breadth from procedural, flavor from ~30 hand-made uniques.

### F. Procedural/affix-only weapons
- The same few base models with Daggerfall-style materials and enchantments driving behavior (fire/frost/poison/shock hits, on-hit spells, charges). Cheapest; matches Daggerfall's own model. Weakness: it feels like reskins, not DRLA variety, unless the fire-mode logic varies (spread, pierce, chain, bounce, thrown-return, charge).

### G. Fully different framing: lower density (owner's added idea, see 4)

## 3. Gap categories (bows, throwing, bombs, contraptions)

- **Archery**: only 4 candidates locally (Ichival, Lightning Crossbow, Ethereal Crossbow, DV Crossbow). Heretical Doom and Romero's Heresy II have crossbows [snippet]. No dedicated longbow/shortbow pack was found. Build in-house: a single projectile archetype (draw time, arc, pierce) plus 6 to 10 bow/crossbow variants and arrow types (tip effects) is cheap in code, and sprites are the main cost. A bow actually fits the Heretic/Hexen mechanic set well (hold-to-charge).
- **Throwing**: Walpurgis flasks (flaming, holy, locust, time bomb, proximity mine), Baselard thrown knives, thrown axes; Brutal Hexen flechettes (not read in detail). DRLA also has grenade-like mechanics worth reusing as code (not as sprites). Strong match to Daggerfall potions. Build the "thrown item" as a consumable archetype.
- **Alchemical bombs, contraptions**: essentially no existing content. Gunpowder-free "alchemist's fire", caltrops, spring traps, ballista, clockwork (Dwemer) devices are original work. The Dwemer angle is canonical Elder Scrolls and gives a legitimate contraption line (crossbow-like bolt launchers, steam). Belcher (Schism) is the only existing contraption and uses cannonballs.
- **Staves/wands/tomes**: oversupplied (~30). Needs pruning and de-duplication rather than sourcing. Realm667 has more (Scepter of the Unrest etc.).

## 4. Owner's added idea: lower density, grounded fights

The question: should No Guns drop DRLA-style slaughter packs for fewer, tougher, more deliberate fights?

What this would change:
- **Weapon variety need shrinks, but not to zero.** With slaughter packs, weapons must be area/fast (the reason DRLA needs many guns). With 3 to 8 enemies per room, 25 to 40 well-differentiated weapons plus affixes is a credible arsenal, and the 41 existing melee weapons stop looking thin. Variety then comes from enemy-specific counterplay (shields, blocking, parry) rather than weapon count.
- **Which mods fit**: Hexen Class Rework / HexArcana (stamina-costing melee) [snippet], War of the Sidhe (stamina melee, enemies drain it) [snippet], Bitter Heretic (melee emphasis) [snippet], Tempered Arms (Hexen weapons rework, frost freeze), Brutal Hexen and Walpurgis (shield/block alt-fires, kicks and fatalities, already in the inventory), Heretic RPG. Heretic/Hexen vanilla monsters are the "fewer but tougher" fit: ettins, centaurs with shields, Dark Bishops, Reivers, Wendigos each take many hits, and Hexen is slower than Doom by design.
- **Monster side**: DRLA Monsters is built for density. For tough, deliberate foes: Hexen/Heretic roster, Heretical Doom Monsters, Legion of Bones, Realm667 Undead Warrior and similar elites. Daggerfall humanoids (guards, knights, orcs) could be shielded melee duelists with simple state machines (block, windup, strafe), which Doom AI can do but needs new code. Daggerfall dungeons also feature rats, spiders, imps: weak swarm types that still work at moderate density.
- **Melee and magic at this pace**: melee wants stamina/block/parry or at least windup telegraphs, or it degenerates to "strafe and spam", the usual failure of Doom-engine melee. Magic wants mana pacing and cooldowns. The owner's idea of a large melee defense bonus fits slower fights better than hordes (in hordes defense and area damage both decay in value).
- **Honest cons**:
  - It contradicts the "slaughter-map-sized packs" design goal in AGENTS.md and the DRLA monster balance. Daggerfall's own dungeon levels are large and heavily populated; sparse encounter tables may feel empty over those map sizes, or the encounter generator needs a second density profile.
  - It adds a second balance target (damage, health, ammo economy), doubling tuning work.
  - Doom's movement, hitscan-less melee and monster AI (no blocking, no real melee tracking, no ranged-kiting AI beyond Doom's) are tuned for fast play; slower combat shows its jank. Dedicated "deliberate" mods (Sidhe, Class Rework) mostly build stamina systems on top of Hexen classes, not on Doom AI, so reuse is limited.
  - Slow melee against many Daggerfall monsters in Doom's 3D space is a known weak point: an unblockable swarm kills a melee player unless there are walls or choke points.
- **Compromise** worth weighing: a No Guns profile with moderate density (packs of 4 to 12, elites present) rather than 30+ packs. This keeps the existing monster/encounter pipeline (just scaled counts) while letting a 40-weapon arsenal suffice.

## 5. Recommendations

1. **Primary: Hybrid E, with density as a tunable (not a fork).** Build a small in-house arsenal framework (bow, thrown, staff/wand, device, melee archetypes) that mirrors Daggerfall's items and materials, plus affixes for variety; hand-extract ~25 to 40 flavorful uniques from Walpurgis, Brutal Hexen, Schism and (once reviewed) Tempered Arms and Heretical Doom. Treat these mods as source material and ask each author, since none of the pages I read state permissive terms.
2. **Monsters: do not try to find one pack.** Compose: Heretic/Hexen roster (decorate-level extraction, with Hexen Shuffler's spawner idea), Legion of Bones for undead, Heretical Doom Monsters and selected Realm667 beasts, plus original orcs/goblins/animals/daedra. Mapping Daggerfall's bestiary to these is a table job, and the gaps (orcs, animals, daedra) need original or reskinned work.
3. **Decide density first.** It is the biggest swing factor on how much arsenal must be built (see section 4). A cheap prototype: run Walpurgis (or Tempered Arms) against Heretic/Hexen monsters at two spawn densities and see whether 25 weapons are enough.
4. **Do not pick "re-theme DRLA" (C) unless sprite art is available.** It has the best mechanics reuse but the worst art cost.
5. Questions for the owner: the license/permission stance for extraction, whether No Guns should share the DRLA density, and who pays for original art (bows, throwing items, contraptions).

## 6. What is unverified

- Contents, counts, licenses and current GZDoom compatibility of every ZDoom-forum and ModDB mod in the tables (snippets only).
- Tempered Arms contents beyond "Hexen weapon mod, v1.6.2, ZScript, frost shards, new axe animations".
- Whether Heretical Doom (and Heretical Doom Monsters) is class-locked.
- Whether Realm667 entries are usable under any license.
- Whether any single mod exceeds ~30 non-gun weapons (I found none, but the search was not exhaustive; e.g. Pandora's Wrath, Combined Arms, Guncaster, Hexen Weapons Improvement Project were surfaced but not read).
