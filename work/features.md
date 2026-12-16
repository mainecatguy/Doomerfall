# Features

Where every feature of the game stands. Filled in 2026-12-13 by an agent from the changelog, branches, cards and backlog. Statuses are subjective judgements from documents, not from play.

The status is a judgement about how the feature plays, not a count of finished cards.

## Format

`##` is an area, `###` is a feature, then always these lines in this order. The viewer reads them, so keep the names exact.

```
### Lockpicking
- Icon: 🔓
- Status: playable
- Works: Minigame on dungeon doors, shops and houses; lockpicks in shops and loot; sounds.
- Missing: The Open and Lock spells.
- Open work: backlog/magic-open-and-lock.md
- Lanes: lockpick, lockpickshops
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done
```

- **Icon** is one emoji. Each area has one too, on an `- Icon:` line right under its `##` heading.
- **Status** is one of these, spelled exactly:
  - `planned`: nothing in the game yet.
  - `started`: some of it is in the game, but a player would notice a big part missing or broken.
  - `playable`: works from start to finish in normal play; what is missing is small.
  - `done (agent)`: an agent believes nothing is left to do.
  - `done (owner)`: the owner confirmed it is done. Agents set this only when the owner says so.
- **Works** and **Missing**: one line each, in words a player would use. `Missing: nothing known` is fine.
- **Open work**: files in `work/` (todo cards, drafts, backlog, questions, concerns), separated by commas, or `none`. Written by
  `scripts/tracking/tracking.py` from each file's `Feature:` line; only entries that are not such items are kept by hand.
- **Lanes**: folders in `work/queue/` that built it, or `none`.
- **Checked**: the date someone last compared this entry with the game or the code.
- **Test save**: the save made for the owner to play-test it, or `none`.
- **Playtested** and **Feedback**: `done` or `not done`: whether the owner has played it, and whether their feedback is dealt with.
  Only the owner's word makes either one `done`. They say so in chat, and whoever hears it updates the line.

A feature is something a player would name ("lockpicking", "fast travel", "townspeople"), not a fix or a single card. Expect 50 or
more. Each feature is listed once, under the area that fits best. Areas can be added, split or renamed.

## World, time and weather
- Icon: 🌍

### Day, night and seasons
- Icon: 🌗
- Status: playable
- Works: Daggerfall's calendar drives day and night light, winter snow and seasonal ground and trees, and the carried light burns outdoors at night.
- Missing: Nothing big; distant ground only follows the season at long range.
- Open work: none
- Lanes: daynight, night, winterground, lights, lightparity, distantlod
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Weather and fog
- Icon: 🌧️
- Status: playable
- Works: Daggerfall's live fog, rain and cricket sounds that stop indoors, windows that glow at night.
- Missing: The same climate and day do not yet give the same weather every game.
- Open work: backlog/weather-fixed-seed.md
- Lanes: weatherseam, loopingaudio
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Overworld terrain and trees
- Icon: 🏞️
- Status: playable
- Works: Real Daggerfall terrain, trees, rocks and plants stand around towns and dungeons, with a distant ring beyond the loaded area.
- Missing: Towns cannot be seen from outside their own area.
- Open work: backlog/distant-town-view.md, backlog/hidden-world-radius.md, backlog/wilderness-trees-same-seed.md
- Lanes: terrain, terrainflats, foliagepop, distantlod
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Outdoor water and swimming
- Icon: 🏊
- Status: playable
- Works: You can swim in Daggerfall's outdoor and dungeon water, and dungeon water over ramps is drawn.
- Missing: Boarding a ship puts you at water level, not on the deck.
- Open work: backlog/ship-boarding.md
- Lanes: outdoorwater
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

## Maps, dungeons and terrain
- Icon: 🗺️

### Towns and building interiors
- Icon: 🏘️
- Status: playable
- Works: Every town, house, shop and tavern is built from Daggerfall's data and can be entered through its real door.
- Missing: Roof overhangs have no solid tops, and a fresh city takes 5 to 7 seconds to build.
- Open work: queue/townoverhangs/held/01.opus.town-overhang-3d-floors.md, backlog/revisit-performance-of-generating-fresh-cities.md, oversights/20261212-building-key-zero-mismatch.md
- Lanes: mapgen, cityload, interiorload, townoverhangs, mapshape, transitions, towndoor, entryroom, location
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Dungeons
- Icon: 🏰
- Status: playable
- Works: Daggerfall dungeons load with their rooms, stairs, lit and dark areas, animated textures, torches and plants. In an Extraction Playtest game, entering a dungeon puts you at a fixed spot inside it that can walk out without a locked door and has no enemy within 10 feet; if no such spot exists, the enemies near it are killed before you arrive.
- Missing: The first visit to a dungeon is slow, and a few graveyards have no entrance. In the Extraction Playtest start, a door a lever opens counts as open, and enemies killed to clear the start spot include quest foes, and may include passive guards (not tested).
- Open work: backlog/first-dungeon-visit-speed.md, backlog/investigate-sealed-5-block-graveyards.md, backlog/audit-and-fix-dungeons.md, oversights/20261214-privateers-hold-ramp-passage-needs-crouch.md, oversights/20261214-route-drops-bot-cannot-fall.md, oversights/20261215-extraction-start-autosave-order.md, oversights/20261215-extraction-start-lever-doors.md
- Lanes: dungeon, dungeonshape, dungeonedges, dungeonsupport, graveyards, badmesh, dais, arrivalspawn
- Checked: 2026-12-15
- Test save: none
- Playtested: not done
- Feedback: not done

### Dungeon traps, trapdoors and moving parts
- Icon: 🕳️
- Status: playable
- Works: Trapdoors drop you through, sinking floors, secret doors and moving walls work, and dungeon actions can set quest flags and ask riddles.
- Missing: Damage and poison traps, casting traps and talking flats only write to the log.
- Open work: backlog/dungeon-action-traps.md, backlog/dungeon-action-cast-spell.md, backlog/dungeon-action-drain-magicka.md, backlog/dungeon-action-dialogue.md, backlog/axis10-trapdoors.md, oversights/20261214-sinking-floors-untested-parts.md
- Lanes: trapdoors, trapfloor, gizmos
- Checked: 2026-12-14
- Test save: none
- Playtested: not done
- Feedback: not done

### Solid collision that matches Daggerfall
- Icon: 🧱
- Status: started
- Works: Dungeon walls, ramps, ceilings and building walls follow Daggerfall's shapes; exact-shape maps are the default for dungeons, towns, castles and building interiors; countryside keeps and building interiors match Daggerfall closely.
- Missing: Castle Daggerfall's and Castle Wayrest's palace walls and one L-shaped town house can be walked through, Castle Daggerfall's east and south wall walks have no top, and dungeons still have invisible walls where Daggerfall has open air.
- Open work: backlog/remaining-collision-mismatches.md, backlog/collision-45-degree-refit.md, backlog/collision-improvement-ideas.md, backlog/exact-collision-gameplay-effects.md, refinement/privateers-hold-bars-no-collision.md, backlog/dungeon-open-air-converter-causes.md, backlog/walk-through-palaces-and-town-house.md, refinement/towncollision-01-architecture-audit.md, refinement/towncollision-02-fix-and-test.md
- Lanes: collisionshape, collisionmetric, flatcollision, exteriorcollision, playercollision, doorsolid
- Checked: 2026-12-14
- Test save: none
- Playtested: not done
- Feedback: not done

### Town map, automap and travel map
- Icon: 🧭
- Status: playable
- Works: The map key opens Daggerfall's town map, dungeon automap or travel map, and the movement keys pan them.
- Missing: Nothing known.
- Open work: none
- Lanes: map, mapkeys, maptextinput
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Area level and danger
- Icon: 📈
- Status: playable
- Works: Every place has an area level from Daggerfall's rules, towns have a danger level, and the travel map names a dungeon's danger.
- Missing: Whether the wilderness gets an area level bonus is undecided.
- Open work: backlog/overworld-area-level.md, backlog/area-level-replaces-player-level.md
- Lanes: arealevel, arealevel-runtime, arealevelall, towndanger, dangerhint
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Oblivion portals and custom maps
- Icon: 🌀
- Status: planned
- Works: Nothing yet.
- Missing: Portals that lead into Doom and custom WAD maps; the Shadow Realm idea.
- Open work: backlog/oblivion-portals.md, future-ideas.md
- Lanes: none
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

## World persistence and saves
- Icon: 💾

### Saving and loading
- Icon: 📀
- Status: playable
- Works: Both games save and load together, with autosaves on map changes, and a plain Daggerfall save can load from Doom's title. Guards and the city watch come back after a load, where they stood. A save whose Doom half is out of date loads from its Daggerfall half, with a message. An Extraction Playtest game saves by hand only through Save and Exit and the DEV: FORCE SAVE test option, keeps two autosaves, and its saves keep their own game's flag whatever flags the next launch has.
- Missing: Saves made before the guard fix lose their guards, and saving during a level-up is unsafe.
- Open work: oversights/20261212-save-during-levelup.md, backlog/save-size-and-load-time.md, backlog/graceful-save-and-load-screen.md, oversights/20261214-town-save-with-city-watch-untested.md, oversights/20261203-held-autosave-dropped-silently.md, refinement/savefallback-02-stale-records-safe.md, queue/extraction/04.opus.gameplay-mutators-menu.md
- Lanes: sync, autosaves, plainsaves, loadfreeze, loadspeed, loadprofile, loadscreen, newgameesc
- Checked: 2026-12-15
- Test save: none
- Playtested: not done
- Feedback: not done

### Total persistence of kills, loot and doors
- Icon: 🪦
- Status: playable
- Works: Dead monsters, taken pickups, dropped piles, opened locks and corpses stay as you left them, and corpses rot after 3 game days.
- Missing: The light place record that would shrink saves is not built, and a place record can be lost.
- Open work: backlog/location-record.md, backlog/place-record-resets.md, backlog/rebuild-load.md
- Lanes: locationstate, locationledger, takenpickups, records, resets, reentry, corpsekeep, corpsedecay, corpses, droppiles
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Same world every game
- Icon: 🎲
- Status: playable
- Works: Loot, house containers, quest items, guards, quest offers and prices come out the same at the same place and time.
- Missing: Weather is not included yet.
- Open work: backlog/weather-fixed-seed.md, backlog/random-or-deterministic-options.md
- Lanes: seeds, lootseeds, fixeddrops, oddseverywhere
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Convert a Daggerfall save
- Icon: 📥
- Status: planned
- Works: A plain Daggerfall save loads from the title, but there is no menu entry that converts it with a pistol and ammo.
- Missing: The conversion menu entry.
- Open work: backlog/convert-daggerfall-save.md
- Lanes: none
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

## Combat and weapons
- Icon: ⚔️

### Doom gunplay
- Icon: 🔫
- Status: playable
- Works: Real-time DRLA weapons with Daggerfall's damage rules applied; every shot credits the gun that fired it.
- Missing: Some mod weapons are unchecked against the damage rules.
- Open work: backlog/weapon-damage-bonus-coverage-test.md, backlog/mod-compatibility-research.md
- Lanes: weapontypes, shotsource, weaponvalues, damagestacking, reflex, monsterdps
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Guns as Daggerfall items
- Icon: 🏷️
- Status: playable
- Works: Every Doom gun is a Daggerfall item with a weight, price, material and picture, can be sold in shops and sits on number hotkeys. An assembled gun takes the new gun's value (its weight is set from the new gun's class, not shown by the test), and enchanted or worn guns keep their value through a save and load.
- Missing: Doom item weights are still defaults. A gun dropped on the floor and picked up comes back at the plain price.
- Open work: backlog/doom-item-weights.md, backlog/inventory-translation.md, oversights/20261214-gun-value-lost-on-floor-pickup.md
- Lanes: gunsource, gunicons, weaponloot, weapontypes, startgun, doomitems, gunsfollowup, gunresearch
- Checked: 2026-12-14
- Test save: Gun Test
- Playtested: not done
- Feedback: not done

### Gun mod packs
- Icon: 🔩
- Status: playable
- Works: DRLA weapon mod packs are Daggerfall items sold in shops and dropped in dungeons; assembling keeps the gun's material.
- Missing: Salvaging a gun into mod packs is blocked.
- Open work: future-ideas.md
- Lanes: weaponmods, modpackuse
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Damage numbers and damage types
- Icon: 💥
- Status: started
- Works: Optional damage numbers show; Daggerfall calculates the bonus once and splash, burn and penetration follow the rules.
- Missing: Thermal, Shock, Poison and Magic damage types and resistances are not mapped yet.
- Open work: refinement/armor-01-damage-types.md, backlog/revisit-damage-and-resistances.md, questions/20261213-cacodemon-other-half.md, oversights/20261214-drla-bonus-adds-ten-percent.md, oversights/20261214-bonus-rounds-small-pellets-down.md
- Lanes: damagetypes, dmgnumbers, energysplash, heat
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Weapon heat
- Icon: 🌡️
- Status: started
- Works: Guns heat up and shimmer as they fire, with launch-setting presets.
- Missing: Per-gun values and the big weapon pulses are still being tuned and drawn.
- Open work: refinement/heat-02-per-gun-heat-values.md, queue/heat/ran/02.opus.per-gun-heat-test-batch.md
- Lanes: heat
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Melee, punch and kick
- Icon: 👊
- Status: playable
- Works: The fist is always on key 1, punch and kick use Daggerfall fatigue, Strength raises melee damage, and F kicks with any weapon out while you keep firing.
- Missing: DRLA's Gothic/Geo gauntlet frames before and after the kick are not drawn. Kick sounds use their own channels, so they do not cut off the gun's sounds as DRLA's do.
- Open work: none
- Lanes: drlafatigue
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Armor and resistances in combat
- Icon: 🛡️
- Status: planned
- Works: Daggerfall's resistances multiply damage the player takes.
- Missing: Armor as damage reduction, Frost as physical resistance and shields are all unbuilt; shields are removed.
- Open work: backlog/shield-support.md, backlog/drla-armor-role.md, refinement/armor-01-damage-types.md, queue/armor/held/02.opus.armor-and-physical-resistance.md, queue/armor/held/03.opus.thermal-label.md
- Lanes: none
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Support for other weapon mods
- Icon: 🧩
- Status: started
- Works: The Schism and Walpurgis mods load beside DRLA and their guns get materials.
- Missing: Not every Schism or Walpurgis gun is supported, and Brutal Doom and Aeons of Death are not.
- Open work: backlog/walpurgis-schism-weapons.md, backlog/aeons-of-death-support.md, backlog/brutal-melee-mods.md
- Lanes: modcompat
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Artifact guns and new gun styles
- Icon: 🌟
- Status: planned
- Works: Nothing yet.
- Missing: Daedric gun versions of Daggerfall's artifacts and more Triad Cannon style guns.
- Open work: backlog/artifact-guns.md, backlog/triad-cannon-style-guns.md
- Lanes: none
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

## Ammo, materials and gun enchantments
- Icon: 💎

### Ammo and ammo tiers
- Icon: 🧨
- Status: playable
- Works: Ammo is Daggerfall inventory stacks in material tiers, with its own icons, names and prices, and sold in shops. Special shells (slugs, fine buckshot, sand) and bullets (twin rounds, small gauge, black powder) change the shot, and each ammo changes the shot's sound. Adamantium and Black Powder pass through to a second enemy, Daedric ammo sets enemies burning, Orichalcum shells make them bleed, and Dwemer bullets throw fragments. Every shell and bullet has its own name, and each has its item text except Silver's, which is missing its enemy-bonus line. A dungeon's ammo keeps its types after loading its arrival autosave.
- Missing: Silver's enemy bonus is undecided, and energy cells are still easy to find; projectile, rail and fixed-pattern guns keep the old ammo bonus instead of the new shot effects; enemies without blood still bleed; Dwemer's small blast is not built; Doom's own guns use the ammo effects but are untested with Daggerfall running; Black Powder misbehaves on some DRLA guns (the Minigun, High-Power Minigun and Demolition Ammo Minigun, the dual Uzis, the Burst Cannon Chaingun, and the Gatling Gun's uneven rests).
- Open work: refinement/silver-ammo-enemy-bonus.md, backlog/elven-ammo-quiet.md, backlog/energy-cell-scarcity.md, oversights/20261212-starter-guns-above-iron.md, refinement/ammotypes-06-hit-effects.md, questions/20261213-black-powder-smoke.md, questions/20261213-daedric-silver-bonus.md, refinement/ammotypes-09-dwemer-recoil.md, backlog/loud-ammo-over-100-volume.md, refinement/ammotypes-10-enemies-without-blood.md, backlog/rail-guns-no-ammo-shot-hook.md, oversights/20261214-projectile-bullets-ignore-new-tiers.md, oversights/20261214-projectile-shotguns-ignore-new-shells.md, oversights/20261214-powder-pause-locks-fire-after-altfire.md, oversights/20261214-powder-pause-never-on-autocannon-amr.md, oversights/20261214-powder-pause-dual-wield-uzi.md, oversights/20261214-powder-more-guns-fire-faster.md, oversights/20261214-powder-nanomachic-stops-after-one-shot.md, oversights/20261214-powder-pause-drops-quick-taps.md, oversights/20261214-powder-gatling-alternating-rests.md, refinement/ammotypes-11-projectile-shotguns.md, oversights/20261214-doom-guns-ammo-untested-with-daggerfall.md, oversights/20261214-mbf21-guns-ignore-special-ammo.md, oversights/20261214-powder-chaingun-flash-without-shot.md, oversights/20261214-powder-longhorn-nano-rest-leaks.md, oversights/20261214-powder-right-hand-refund.md, oversights/20261214-luck-ammo-drop-lost-on-save.md, backlog/ammo-and-materials-mod.md, refinement/mutators-special-ammo-and-materials.md
- Lanes: ammo, ammotiers, ammoinv, ammoicon, ammoname, ammopile, ammoprices, ammosize, ammosizefix, autoreload, storeammo
- Checked: 2026-12-14
- Test save: Gun Test
- Playtested: not done
- Feedback: not done

### Gun materials
- Icon: 🥇
- Status: playable
- Works: Guns from Iron to Daedric carry a Daggerfall material that scales damage, shows in the name and is drawn in the material's colour. A shot keeps the bonus of the gun and ammo that fired it, even after a gun switch (tested only with a stand-in for Daggerfall). The loaded ammo changes the muzzle flash of 97 DRLA bullet and shell guns in the engine (shown with a test flag); a reload in a real Daggerfall session has not been checked. From the disk cache most guns redraw in under 20 ms and the slowest in up to about 90 ms; a first equip with nothing cached takes up to about 380 ms. Everything gun drawing counts stays under 500 MB (measured peak 410 MB with every gun, metal and ammo), and guns and looks not used lately are freed.
- Missing: Daggerfall's material hit bonus is not yet a damage bonus. Gun drawing still uses more graphics card memory than it counts (flash frames are whole-screen pictures).
- Open work: backlog/tint-prefetch.md, backlog/projectiletag-file-loaded-twice.md, oversights/20261214-gunflash-reload-rebuilds-whole-set.md, oversights/20261214-gun-drawing-threads-frame-rate.md, backlog/gun-drawing-box-format.md, oversights/20261214-gun-pictures-first-equip-freeze.md, oversights/20261214-bright-frames-taken-for-shots-other-guns.md, oversights/20261214-gun-memory-leftovers.md, oversights/20261214-gun-cache-shared-between-builds.md, oversights/20261214-gun-cache-checks-not-covered.md, backlog/ammo-and-materials-mod.md, refinement/mutators-special-ammo-and-materials.md
- Lanes: weaponmaterials, materials, doommaterial, materialtint, droplabel
- Checked: 2026-12-14
- Test save: Gun Test
- Playtested: not done
- Feedback: not done

### Gun enchantments
- Icon: ✨
- Status: playable
- Works: The item maker enchants guns with Daggerfall enchantments, and Intelligence and Personality scale their damage.
- Missing: Some enchantments do nothing on guns and are hidden; the Soul Bound ones can force useless powers.
- Open work: backlog/enchantment-gap-analysis.md, backlog/magic-enemy-class-enchantments.md, backlog/soulbound-gun-forced-enchantments.md
- Lanes: gunenchantments, enchantedguns, enchantgunskills
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

## Monsters and encounters
- Icon: 👹

### Doom monster packs in dungeons
- Icon: 👾
- Status: playable
- Works: Daggerfall's monsters are replaced by seeded Doom packs sized to the dungeon, and entrances are kept safe.
- Missing: Pack variety and the roster are still plain.
- Open work: backlog/improve-the-random-enemy-roster.md, backlog/boss-leaders.md, backlog/underwater-markers.md, questions/20261212-see-through-monsters.md, refinement/test-saves-monster-rooms.md
- Lanes: encounters, dungeonpickups, entryroom, invisible, hitboxcheck, nodraw
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Outdoor packs
- Icon: 🦇
- Status: started
- Works: Seeded packs roam the wilderness and towns at night (inside the town's own map too, leaving at dawn and back the next night), and quest ambushes use them. A killed pack's bodies stay where they fell after walking 2 km away and back, and no found member of the pack came back to life. The old placeholder monster packs are gone, also from older saves.
- Missing: One pack member was once never found in Doom.
- Open work: oversights/20261214-pack-member-vanishes-in-countryside.md
- Lanes: outdoorpacks, outdoorredo
- Checked: 2026-12-14
- Test save: none
- Playtested: not done
- Feedback: not done

### Ambushes while resting
- Icon: 🌙
- Status: playable
- Works: Resting in a dungeon can bring a Doom monster pack.
- Missing: Nothing known.
- Open work: none
- Lanes: randomencounters, restenemies
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Civil War armies
- Icon: 🚩
- Status: playable
- Works: Civil War rooms hold two armies that fight each other and attack you on sight.
- Missing: Fallen armies are not shown as decorative corpses.
- Open work: backlog/decorative-corpses.md
- Lanes: civilwar
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Sleeping and unaware monsters
- Icon: 😴
- Status: started
- Works: Monsters in dungeons look toward the nearest door and wait idle until they notice you.
- Missing: Some monsters sleep through noise.
- Open work: backlog/sleeping-enemies-bug.md, backlog/should-open-doors-block-monster-sight.md
- Lanes: facing, passiveguards
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

## Townspeople and dialogue
- Icon: 🧑‍🤝‍🧑

### Townspeople
- Icon: 🚶
- Status: playable
- Works: People walk by day schedules, stand in pairs and circles, appear and vanish at real doors and stay dead when killed. Homes, work and stops are only buildings with a street door, and each person's places are all different (guards walk four stops).
- Missing: People cannot walk through Gothway Garden's cemetery.
- Open work: refinement/townspeople-06-paths-on-the-real-map.md, refinement/townspeople-07-climb-and-open-doors.md, refinement/townspeople-standing-spots-off-the-road.md
- Lanes: townspeople, npcs, npcwander, townhomes, townlookback, townscorpse, npckill
- Checked: 2026-12-14
- Test save: none
- Playtested: not done
- Feedback: not done

### Talking to people
- Icon: 💬
- Status: playable
- Works: Use on a townsperson opens Daggerfall's talk window, and the shop greeting shows when you enter.
- Missing: Nothing known.
- Open work: none
- Lanes: dialogue, outdoortalk, npcs
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Find NPC
- Icon: 📍
- Status: playable
- Works: A control on the N key points a gold chevron at the person you look for.
- Missing: Nothing known.
- Open work: none
- Lanes: findnpc, findnpccontrol
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Fighting townspeople
- Icon: 🗡️
- Status: planned
- Works: Nothing yet.
- Missing: Hostile townspeople fight as Doom bots with their own looks and weapons.
- Open work: backlog/hostile-npc-sprites.md, backlog/npc-self-defense-doom-bot.md, backlog/greater-npc-bot-variety.md
- Lanes: none
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

## Quests
- Icon: 📜

### Daggerfall quests
- Icon: 📖
- Status: playable
- Works: Quest givers, quest people, items and foes appear in Doom (quest people deep in a dungeon too, from the moment you enter), quests repeat the same way each game, and the journal opens on J.
- Missing: Several quests are stuck or stubbed, and some quest steps wait on dungeon actions.
- Open work: backlog/quests-full-version.md, backlog/quest-reward-scaling.md, backlog/quest-targets-in-mook-packs.md, oversights/20261212-quest-uid-faces-history.md, refinement/test-saves-quests.md
- Lanes: quests, questsbasic, questsfull, questnpcs, questfaces, questfoes, questgold, questrewards
- Checked: 2026-12-14
- Test save: none
- Playtested: not done
- Feedback: not done

### Quest travel and teleports
- Icon: 🌠
- Status: playable
- Works: Quest moves between places work, a failed one explains itself, and quest foes can be calmed.
- Missing: Nothing known.
- Open work: none
- Lanes: questsfull
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Main quest
- Icon: 👑
- Status: started
- Works: All 35 main quest stages start and Doom enters their 20 dungeons; the stages have fixed levels. A quest enemy killed in play moves its stage on (checked by the test bot).
- Missing: The dungeon enemy themes and the story-return refill wait on the owner; several steps are untested by walking; the test bot cannot yet walk to every quest target, and in one test run a quest person placed in a dungeon did not appear in Doom (medium confidence; may not happen in normal play). Loading a save made inside 9 of 18 main quest dungeons (city palaces, Scourg Barrow) crashes Doom (the saves were made with the test flags; a normal game has not been checked); the test bot has finished only 2 dungeons by itself.
- Open work: questions/20261212-main-quest-dungeon-themes.md, questions/20261212-main-quest-revisit-refill.md, backlog/support-main-quest-dungeon-quest-steps.md, refinement/test-saves-quests.md, backlog/questbot-town-gate-names-and-locked-doors.md, oversights/20261214-mainquest-dungeon-walk-data-closed.md, backlog/questbot-finish-more-main-quest-dungeons.md, oversights/20261214-mainquest-replay-test-unreliable.md
- Lanes: mainquest, mainquestlevels
- Checked: 2026-12-14
- Test save: none
- Playtested: not done
- Feedback: not done

## Crime and guards
- Icon: 🚨

### Guards turn hostile
- Icon: 💂
- Status: playable
- Works: Guards become Doom bots after a crime, in towns and outdoors, and passive guards act as in Daggerfall.
- Missing: Only one kind of bot guard; better guard behaviour is shelved.
- Open work: backlog/guard-variety.md, backlog/guard-behavior-and-pathfinding.md
- Lanes: guards, guardsbetter, outdoorguards, passiveguards
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Bounties, jail and surrender
- Icon: ⛓️
- Status: planned
- Works: Nothing yet.
- Missing: Daggerfall's reputation, bounty, surrender and court rules around crime.
- Open work: none
- Lanes: none
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

## Player health, death and status effects
- Icon: ❤️

### Hit points and damage taken
- Icon: 🩸
- Status: playable
- Works: Max HP comes from Endurance and level, Willpower reduces damage taken and health pickups follow your max.
- Missing: The Megasphere's HP value and Agility dodging are open.
- Open work: backlog/megasphere-max-plus-100.md, backlog/willpower-effects-review.md
- Lanes: hpformula, maxhp, attributes
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Death
- Icon: 💀
- Status: playable
- Works: Death shows Daggerfall's screen with Load Last Save, Load Game and Main Menu. In an Extraction Playtest game, death is a 3-second blackout and you wake in the City of Daggerfall or your homebase with the same skills, losing carried items and gold (gold loss is the card's reading of the owner's rule, not confirmed) but keeping horse, wagon and its load, bank gold, houses and ship (houses tested only as a fake record) and, in the code, quest items (not tested in the game).
- Missing: A death can leave the two games out of step. Keeping quest items on death was never tested in the game. With no gold after a death, fast travel is refused.
- Open work: oversights/20261212-death-desync.md, backlog/extraction-remove-test-saves.md, oversights/20261215-quest-items-kept-on-death-untested.md, oversights/20261215-extraction-no-fast-travel-after-death.md
- Lanes: deaths
- Checked: 2026-12-15
- Test save: none
- Playtested: not done
- Feedback: not done

### Poison, burn and status boxes
- Icon: ☠️
- Status: playable
- Works: Doom poison goes through Daggerfall, burn pays damage over 3 seconds and Y shows Daggerfall's status boxes.
- Missing: Doom monsters cannot infect you with disease, and monsters have no status effects.
- Open work: backlog/status-effects-on-mooks.md, future-ideas.md, questions/20261213-daggerfall-damage-through-doom.md
- Lanes: poisonrules, statuskey
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Lycanthropy and vampirism
- Icon: 🐺
- Status: planned
- Works: Nothing yet.
- Missing: Whole conditions and beast forms.
- Open work: backlog/lycanthropy-and-vampirism.md
- Lanes: none
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Exhaustion
- Icon: 😮‍💨
- Status: planned
- Works: Daggerfall's fatigue is used for punching and climbing.
- Missing: Slowing and collapsing instead of passing out is unbuilt.
- Open work: backlog/exhaustion-rework.md
- Lanes: none
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

## Movement
- Icon: 🏃

### Walking, running and jumping
- Icon: 👟
- Status: playable
- Works: Doom movement scaled by Speed and encumbrance, with Jumping and Running skills, free short falls and no fall damage at Jumping 75.
- Missing: Footsteps while riding and on dirt are wrong.
- Open work: backlog/footsteps-riding-and-dirt.md
- Lanes: jumpfollowup, collisionmetric
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Climbing
- Icon: 🧗
- Status: playable
- Works: You can climb steep surfaces, with speed following Speed.
- Missing: Advanced climbing and Daggerfall's slope limits are not matched.
- Open work: backlog/climbing-levitation-and-steep-surfaces.md
- Lanes: climb
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Horses, carts and levitation
- Icon: 🐴
- Status: planned
- Works: The Levitate spell lets you fly.
- Missing: Riding changes Doom movement.
- Open work: backlog/horseback-riding.md, backlog/climbing-levitation-and-steep-surfaces.md
- Lanes: none
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

## Magic
- Icon: 🪄

### Casting spells
- Icon: 🔥
- Status: playable
- Works: Daggerfall's spellbook and magicka work in Doom; self and touch spells and crowd spells land with Doom range and line of sight, and X recasts.
- Missing: Damage spells are not rebuilt on Schism effects and casting speed is only limited by the animation.
- Open work: backlog/damage-magic-rework.md, backlog/spell-recast-speed.md, questions/20261212-spell-level-dice.md, questions/20261212-own-area-spell-damage.md, questions/20261212-disintegrate-big-monsters.md
- Lanes: magic, magicka, magicmenu, damagespells
- Checked: 2026-12-13
- Test save: Magic Test
- Playtested: not done
- Feedback: not done

### Mark and Recall
- Icon: 📌
- Status: playable
- Works: Recall returns you to a marked place across maps.
- Missing: Daggerfall's single anchor only; the 12-slot idea is after release.
- Open work: none
- Lanes: magic
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Soul Trap and soul gems
- Icon: 🔷
- Status: playable
- Works: Soul Trap works on Doom monsters and fills soul gems the item maker accepts.
- Missing: Soul Bound items are unbuilt.
- Open work: backlog/magic-soul-bound.md
- Lanes: magic
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Open and Lock spells
- Icon: 🗝️
- Status: planned
- Works: Nothing yet.
- Missing: The Open and Lock spells on doors.
- Open work: backlog/magic-open-and-lock.md
- Lanes: none
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Spells against enemies
- Icon: 🧙
- Status: started
- Works: Paralyze, Silence, Pacify and Charm work on Doom monsters.
- Missing: Detect, Dispel and ranged-attack effects on monsters.
- Open work: backlog/magic-effects-on-enemies.md, backlog/magic-vs-monster-attacks.md
- Lanes: magic
- Checked: 2026-12-13
- Test save: Magic Test
- Playtested: not done
- Feedback: not done

### Artifacts and strike enchantments
- Icon: 🏺
- Status: planned
- Works: Nothing yet.
- Missing: Mehrunes' Razor, the Wabbajack, Sanguine Rose and Cast When Strikes.
- Open work: backlog/magic-strike-artifacts.md, backlog/friendly-monster-artifacts.md, backlog/magic-enchantment-drawbacks.md
- Lanes: none
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Potions
- Icon: 🧪
- Status: started
- Works: Healing restores three times as much.
- Missing: Potion rules are unchecked against the magic rework.
- Open work: backlog/magic-rework-potions.md
- Lanes: magic
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

## Loot, shops and economy
- Icon: 💰

### Monster drops
- Icon: 🎁
- Status: playable
- Works: Every kill rolls a Daggerfall drop and Luck gives extra ammo.
- Missing: Doom's own native drops remain.
- Open work: backlog/review-native-doom-monster-drops.md
- Lanes: drops, killdrops, luckdrops, fixeddrops
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Dungeon and building loot
- Icon: 🪙
- Status: playable
- Works: Treasure piles, DRLA loot in rooms, containers and gizmo kits follow the place's level and persist; the BFG is uncommon.
- Missing: Supply crates are gone and floor labels flash plain names.
- Open work: backlog/floor-gun-label.md, backlog/area-loot-identity.md, oversights/20261212-culling-quest-items-indoor.md
- Lanes: groundloot, droppiles, maploot, containers, housepickups, weaponloot
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Shops
- Icon: 🏪
- Status: playable
- Works: Shops have levels, favoured stock, delivery days and restocking; you buy and sell guns and ammo through Daggerfall's menus; closed shops stay shut.
- Missing: How many guns shops stock is undecided.
- Open work: questions/20261212-shop-gun-count.md, backlog/shop-salvage-lots.md, queue/bugfix/held/28.sonnet.drop-duplicate-shop-shelves.md
- Lanes: shoplevels, shopmenu, storeammo, ammoprices
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Pickups
- Icon: 🧲
- Status: playable
- Works: Health and ammo pick up on touch, everything else with Use; dropped pickups are remembered.
- Missing: Hotkey check also counts Ctrl and Alt squares.
- Open work: backlog/hotkeys-plain-squares.md
- Lanes: pickups, pickuplean, autopickup, takenpickups
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Banks, houses and wagons
- Icon: 🏦
- Status: planned
- Works: Nothing yet.
- Missing: Daggerfall's banks, houses for sale and wagons.
- Open work: none
- Lanes: none
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

## Inventory and items
- Icon: 👜

### Inventory
- Icon: 🗃️
- Status: started
- Works: Daggerfall's own inventory opens inside Doom, with a four-column player list and Doom guns and ammo as items.
- Missing: Daggerfall's tabs fit Doom gear poorly, and the inventory is due a rethink.
- Open work: backlog/rethink-inventory.md, backlog/grid-inventory.md, backlog/skyrimify-ui.md
- Lanes: expandedinv, items
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Hotkeys
- Icon: ⌨️
- Status: playable
- Works: Number keys draw guns held in Daggerfall's hotkey table and a HUD row shows them. Armor on a hotkey goes on and off with its enchantment.
- Missing: Spells and items on hotkeys, and clothing.
- Open work: backlog/doom-weapon-equipping-and-hotkeys.md, backlog/hotkey-clothing.md
- Lanes: hotkeys, hotkeyunique, hotkeylook
- Checked: 2026-12-14
- Test save: none
- Playtested: not done
- Feedback: not done

### Item maker and enchanting
- Icon: ⚗️
- Status: playable
- Works: The item maker enchants guns.
- Missing: Shield and ring work for artifacts.
- Open work: backlog/auriels-shield-ring.md, backlog/spellbreaker-ring.md
- Lanes: enchantgunskills
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

## Doors and locks
- Icon: 🔒

### Doors
- Icon: 🚧
- Status: playable
- Works: Doors swing on hinges, open doors block movement, and every door exits the dungeon or building it should.
- Missing: Doors do not swing both ways, and big monsters cannot pass some doorways.
- Open work: backlog/doors-that-swing-in-both-directions.md, backlog/monsters-at-doors.md, backlog/every-door-exits.md
- Lanes: interiordoors, doorsolid
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Lockpicking
- Icon: 🔐
- Status: playable
- Works: A minigame on dungeon doors, shops and houses, with lockpicks in shops and loot, and sounds.
- Missing: The Open and Lock spells.
- Open work: backlog/magic-open-and-lock.md, backlog/locked-doors-with-daggerfalls-requirements.md
- Lanes: lockpick, lockpickshops
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Opening hours and town gates
- Icon: 🕘
- Status: started
- Works: Closed shops and locked houses stay shut by Daggerfall's hours and lock rules.
- Missing: Town gates do not follow day and night.
- Open work: backlog/town-gates-follow-day-and-night.md
- Lanes: towndoor
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

## Stealth
- Icon: 🥷

### Sneaking, stealing and backstab
- Icon: 🤫
- Status: started
- Works: Crouching shows Sneaking, Use then steals, and backstabbing hits up to five times harder on unaware enemies.
- Missing: No detection bar; sound and sight detection are not done.
- Open work: none
- Lanes: stealmode
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

## Rest and travel
- Icon: 🛏️

### Resting
- Icon: 😪
- Status: playable
- Works: Daggerfall's rest menu works from a key, and resting is blocked while monsters are near.
- Missing: Nothing known.
- Open work: none
- Lanes: rest, restsync, restenemies
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Fast travel
- Icon: 🚀
- Status: playable
- Works: Daggerfall's travel map moves both games to the same place, with a danger word, logbook travel and a transport menu on T.
- Missing: Travel can end in the overworld, has no loading pause, and Doom monsters do not block it.
- Open work: oversights/20261212-fast-travel-ends-in-overworld.md, backlog/doom-monsters-block-fast-travel.md, queue/extraction/05.opus.dungeons-known-at-start.md
- Lanes: fasttravel, travelhint, traveloptions, devtravel, teleport, sheettravel
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

## Character, skills and perks
- Icon: 🎓

### New game and character creation
- Icon: 🆕
- Status: started
- Works: Doom's New Game runs Daggerfall's real character creation, with Doomguy as a preset class.
- Missing: The final class and difficulty flow and true attribute bonuses are not in.
- Open work: backlog/full-daggerfall-new-game-flow.md, backlog/creation-attribute-bonuses.md, questions/20261212-starting-class-weapon.md, oversights/20261214-newgame-start-deadline-under-load.md
- Lanes: newgame, newgamedriver, newstart, noclass, startstuck
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Attributes
- Icon: 💪
- Status: playable
- Works: Each attribute has a rule in Doom, such as Strength carrying and melee, Agility reloads and Luck drops, and attribute help shows both texts.
- Missing: The Agility dodge is undecided.
- Open work: refinement/attribute-descriptions-text-size.md
- Lanes: attributes, sheetattributes, governingattr
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Skills and skill XP
- Icon: 📚
- Status: playable
- Works: Skills rise from use, with Daggerfall's fanfare, and new gun skills replace the monster languages.
- Missing: Dodging and the original blade skills are not working in Doom.
- Open work: backlog/dodging-skill.md, backlog/original-weapon-skills.md, backlog/revisit-languages.md, backlog/drlax-classes-skill-tree.md
- Lanes: skills, skillcore, skillbasics, skillconverter, skillxpcheck, skillsnow, skillresearch, skillmenu
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Gun skill perks
- Icon: 🎯
- Status: playable
- Works: Pistols, Rifles, Shotguns, Automatics, Explosives, Energy Weapons and Jumping have perks at 25, 50, 75 and 100 with popups.
- Missing: A perks screen with toggles is unbuilt.
- Open work: backlog/perks-screen.md, backlog/projectile-shotgun-pellets.md, backlog/nanomachic-rifle-mode.md, oversights/20261213-untagged-deferred-gun-shots.md
- Lanes: skillperks, perknumbers, perkpopups
- Checked: 2026-12-14
- Test save: Gun Test
- Playtested: not done
- Feedback: not done

### Levelling up
- Icon: ⬆️
- Status: playable
- Works: Level-up works through Daggerfall's windows; Doomguy gets 25 HP a level.
- Missing: A level-up during a save is unsafe.
- Open work: oversights/20261212-save-during-levelup.md
- Lanes: levelup
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

## HUD and menus
- Icon: 🖥️

### Doomerfall HUD
- Icon: 📊
- Status: playable
- Works: A HUD with ammo tier icons, hotkey row, and Daggerfall's messages at the top of the screen.
- Missing: Powerup timers are not shown.
- Open work: backlog/hud-powerup-timers.md, backlog/persistent-info-toggle.md
- Lanes: hud, hudmessages
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Daggerfall windows in Doom
- Icon: 🪟
- Status: playable
- Works: Daggerfall's windows, in its font, show over the paused Doom view and the mouse works.
- Missing: the Create Item list's close-key block has not been run in a test.
- Open work: none
- Lanes: menus, menufont, menumouse, menures, menubackdrop, tabmenu
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Controls and key layout
- Icon: 🎮
- Status: playable
- Works: The owner's default key layout on a fresh install (F kick, G cast, C character, B spellbook, T fast travel and the rest), keeping keys you changed; plain Doom keeps its keys.
- Missing: The hotkey modifier keys (Ctrl, Alt) can't be moved to other keys.
- Open work: none
- Lanes: keybinds, usekey, statuskey
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Looking at things
- Icon: 👁️
- Status: playable
- Works: Names show under the crosshair from 125 units for items, doors, containers and monsters, and Info works on building doors.
- Missing: A plain Doom name flashes first on floor guns.
- Open work: backlog/floor-gun-label.md
- Lanes: looklabel, uselabels, infomode, infotoggle, infovanilla
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Loading screen
- Icon: ⏳
- Status: playable
- Works: A black Loading screen covers long operations.
- Missing: Nothing known.
- Open work: none
- Lanes: loadscreen
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Player manual
- Icon: 📘
- Status: started
- Works: A manual exists with hit points.
- Missing: Most rules decided so far are not written for players.
- Open work: backlog/player-manual.md
- Lanes: none
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

## Look, sound and music
- Icon: 🎨

### Daggerfall look
- Icon: 🖼️
- Status: playable
- Works: Daggerfall's meshes, textures, dark dungeons, torches and lit windows appear in Doom, and gun colours show materials.
- Missing: Texture pack and lighting mod support.
- Open work: backlog/support-texture-packs-and-lighting-mods.md, backlog/texture-pack-sharing.md
- Lanes: visualparity, lights, lightparity, materialtint
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

### Sound and music
- Icon: 🔊
- Status: started
- Works: Footsteps follow the ground, daggerfall sounds play, lockpicking has its own sounds.
- Missing: Daggerfall's music is not confirmed in Doom.
- Open work: none
- Lanes: loopingaudio
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

## Engine link, loading and performance
- Icon: 🔗

### Two games, one world
- Icon: 🔌
- Status: playable
- Works: Daggerfall Unity and UZDoom share position, HP, time and state through a bridge, started by a launcher that closes both together.
- Missing: Some network commands misparse. Pausing Doom when Daggerfall pauses for any other reason is not built (it would lock both games paused); see work/notes/20261213-162759-pausesync.md.
- Open work: backlog/turn-off-daggerfalls-3d-simulation.md, oversights/20261203-culled-objects-outdoor-loot.md, oversights/20261203-zscript-const-false-if-break-hang.md, oversights/20261214-quest-shield-untested-parts.md
- Lanes: bridge, bridgeversion, netcommand, netevents, busyheartbeat, launcher, sync, harness
- Checked: 2026-12-14
- Test save: none
- Playtested: not done
- Feedback: not done

### Load times and performance
- Icon: ⚡
- Status: started
- Works: A hidden Daggerfall world uses little memory and towns load much faster.
- Missing: Returning to the City of Daggerfall freezes about 1.2 seconds.
- Open work: backlog/city-return-freeze.md, backlog/first-dungeon-visit-speed.md, refinement/town-cache-version-key.md, oversights/20261203-drla-level30-perf-cliff.md
- Lanes: loadspeed, loadprofile, cityload
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done

## Install and launcher
- Icon: 🛠️

### Play installer and launcher
- Icon: ⚙️
- Status: playable
- Works: One installer assembles a playable folder and one launcher starts both games. Reinstalling keeps Daggerfall's settings, key bindings and saves.
- Missing: The installer can leave an older build, Unity licensing needs the owner, some graphics and sound options reset to on at every start, and Doom keeps running when you alt-tab away.
- Open work: oversights/20261212-play-install-old-build.md, backlog/player-install-guide.md, oversights/20261214-play-install-sound-dll-source.md, refinement/creation-sound-follows-doom-volume.md, refinement/launcher-first-run-settings.md, refinement/launcher-pause-in-background.md, oversights/20261214-daggerfall-error-dialog-unseen.md
- Lanes: launcher, cleanlaunch, quietlaunch
- Checked: 2026-12-14
- Test save: none
- Playtested: not done
- Feedback: not done

### Release packaging
- Icon: 🚢
- Status: planned
- Works: Nothing yet.
- Missing: One command that builds and packages a release.
- Open work: backlog/release-packaging.md
- Lanes: none
- Checked: 2026-12-13
- Test save: none
- Playtested: not done
- Feedback: not done
