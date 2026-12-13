# Backlog

Work that needs owner input or depends on unfinished work. **Automated loops never take work from this index or `work/backlog/`.**

This is a one-line-per-item index. Open an item's file only when you need its details. Each file starts with what the item is waiting on. To add an item, create `work/backlog/<slug>.md` and add one line here. When an item moves to `work/todo.md` or is finished, move its details there or to `CHANGELOG.md` and `work/notes/`, then delete its file and line.

## Engine bridge

- [Turn off Daggerfall's 3D simulation](backlog/turn-off-daggerfalls-3d-simulation.md): Run DFU logic and 2D UI without its 3D world.

## MVP

- [Crowd spell gold price as Daggerfall (extremely low priority)](backlog/crowd-spell-gold-price.md): Price from magicka cost (owner, 2026-12-10).
- [Avoid Death 10% or 30% (extremely low priority)](backlog/avoid-death-hp.md): Stays 10%; parked (owner, 2026-12-10).
- [Make some billboard flats solid (low priority)](backlog/solid-flats.md): Deferred indefinitely (owner, 2026-12-10).
- [First dungeon visit too slow](backlog/first-dungeon-visit-speed.md): 7-47 s converting on first visit; revisit (owner, 2026-11-27).
- [Remove the city return freeze](backlog/city-return-freeze.md): Returning to the City of Daggerfall still freezes for about 1.2 s.
- [Run the trapdoor checks on every dungeon (low priority)](backlog/run-all-trapdoors.md): Full run across all dungeons. Not now (owner, 2026-11-24).
- [Rotating walk-on trapdoors (axis 10)](backlog/axis10-trapdoors.md): Find how classic Daggerfall turns them. Not now.
- [Guard variety](backlog/guard-variety.md): More kinds of Doom guards than one Doomguy bot type.
- [Turn off Daggerfall's resets and respawns](backlog/turn-off-daggerfall-resets.md): Total persistence, no vanilla resets.
- [Lightweight location record](backlog/location-record.md): Rebuild places from the seed and store only dead, wounded and awake mooks, used-up things and doors, in one Daggerfall copy. Replaces location ledger cards 2-3.
- [Save size and load time](backlog/save-size-and-load-time.md): Measure load time with many cleared dungeons; segment world facts only if needed.
- [Place record can be lost](backlog/place-record-resets.md): Locks and taken pickups reset; queued record dropped at start. Owner to check.
- [Untaken pickups in the record](backlog/untaken-pickups-record.md): Store only taken ones; low priority.
- [Rebuild load](backlog/rebuild-load.md): A save survives a broken Doom snapshot by rebuilding from Daggerfall's ledger. Stage 4 of the location state plan.
- [Quest reward scaling](backlog/quest-reward-scaling.md): Future design for how quest rewards scale.
- [Persistent Info toggle (on hold)](backlog/persistent-info-toggle.md): On hold until play-tested.
- [Guard behavior and pathfinding (delayed indefinitely)](backlog/guard-behavior-and-pathfinding.md): Do not raise. Owner, 2026-11-24.
- [Moonstone and Mithril ammo are quiet](backlog/elven-ammo-quiet.md): Silent on one-shot kills, and `reduced_noise` halves aggro and gun volume.
- [Revisit languages](backlog/revisit-languages.md): The nine monster languages are removed for now (their slots hold the gun skills). Maybe re-add them later.
- [Silver ammo bonus against certain enemy types](backlog/silver-ammo-enemy-bonus.md): Also on Daedric. Needs the enemy types and bonus size.
- [Check the magic rework against potions (before release)](backlog/magic-rework-potions.md): Waits on the magic rework; potion and healing HP restoration must end up 3x.
- [Perks screen with perk toggles](backlog/perks-screen.md): Players open a perks screen and can turn their perks off if they wish.
- [Megasphere gives max HP plus 100](backlog/megasphere-max-plus-100.md): Daggerfall max + 100 instead of 200. Future.
- [Decide Doom item weights](backlog/doom-item-weights.md): Replace the default weight once Doom items live in Daggerfall's inventory.

The MVP target is that the player can run around the world, kill enemies, enter and exit towns, use the fast travel menu, and do other basic things. Position sync, the fast travel menu, and synchronized saving and loading are in `work/todo.md`. Everything in this section is required before MVP is complete. Items come after the others and depend on the inventory menu.


## NPCs

The initial scope is stationary and passive NPCs, including wanderers, that follow Daggerfall's rules on being killed (owner, 2026-11-23). Each interaction is its own task.

- [Talk to stationary NPCs](backlog/talk-to-stationary-npcs.md): Interact opens Daggerfall's real talk window.
- [NPC shops and services](backlog/npc-shops-and-services.md): Open real trade and service windows.
- [NPC quest givers](backlog/npc-quest-givers.md): Run real quest offers and turn-ins.
- [Quests: the full version](backlog/quests-full-version.md): What the basic quest stand-ins left out, and the quests still stuck.
- [Hostile NPC sprites](backlog/hostile-npc-sprites.md): Choose visuals for NPCs that fight.
- [NPC self defense with one Doom bot](backlog/npc-self-defense-doom-bot.md): Hostile NPCs use one bot template.

## Overworld and towns

- [Weather from a fixed seed (low)](backlog/weather-fixed-seed.md): Same climate and day, same weather.
- [Footsteps while riding and on dirt (low)](backlog/footsteps-riding-and-dirt.md): No walking steps mounted; soft steps on dirt floors.
- [Hidden world radius](backlog/hidden-world-radius.md): Follow Doom's loaded area; compatible with distant LODs.
- [Distant town view](backlog/distant-town-view.md): Show real towns from outside their playable area.
- [Town gates follow day and night](backlog/town-gates-follow-day-and-night.md): Gates follow Daggerfall's time cycle.
- [Identify and sort problem location groups](backlog/identify-and-sort-problem-location-groups.md): List and rank locations that do not fit one map.
- [Revisit performance of generating fresh cities](backlog/revisit-performance-of-generating-fresh-cities.md): Profile and reduce 5 to 7 second conversions.
- [Overworld monsters outside the loaded window](backlog/overworld-monsters-outside-the-loaded-window.md): Decide their fate off-window. On hold.
- [Overworld area level](backlog/overworld-area-level.md): Whether the wilderness inherits a level bonus from its area or nearby places. Needs a chat.

- [Reach outdoor loot piles from Doom](backlog/reach-exterior-piles.md): List piles dropped outdoors in Doom and let the player take them.
- [Ship boarding lands in the water](backlog/ship-boarding.md): Boarding either ship puts the player at water level, not on deck; the travel event carries no height.

## Dungeons

- [Audit and fix dungeons](backlog/audit-and-fix-dungeons.md): Convert main quest and sample dungeons, fix breakage.
- [Support main quest dungeon quest steps](backlog/support-main-quest-dungeon-quest-steps.md): Reverse engineer and support their quest steps.
- [Investigate sealed 5-block graveyards](backlog/investigate-sealed-5-block-graveyards.md): Check two dungeons with disconnected blocks.
- [Advanced climbing](backlog/advanced-climbing.md): Daggerfall Unity's advanced climbing in Doom (owner, 2026-11-26).
- [Climbing, levitation, and steep surfaces](backlog/climbing-levitation-and-steep-surfaces.md): Match DF slope limits, climbing, and levitation.
- [Exhaustion rework](backlog/exhaustion-rework.md): Slow and collapse instead of passing out or dying.
- [Dungeon actions: dialogue](backlog/dungeon-action-dialogue.md): Type 29 on 79 NPC flats only logs today.
- [Dungeon actions: door info text](backlog/dungeon-action-door-text.md): Type 99 on 120 castle doors. Needs an owner answer on angering guards.
- [Dungeon actions: traps](backlog/dungeon-action-traps.md): Types 21-27 hurt and poison only log today.
- [Dungeon actions: cast spell](backlog/dungeon-action-cast-spell.md): Type 9 only logs today.
- [Dungeon actions: drain magicka](backlog/dungeon-action-drain-magicka.md): Type 28 only logs today.

## Inventory

- [Skyrim-style UI and SWF support](backlog/skyrimify-ui.md): Restyle menus after Skyrim; SWF support in both engines (owner, 2026-11-27).
- [Rethink the inventory window](backlog/rethink-inventory.md): Daggerfall's tabs fit Doom gear poorly. Design chat with the owner first.
- [Doom weapon equipping and hotkeys](backlog/doom-weapon-equipping-and-hotkeys.md): Assign Doom weapons, items, and spells to hotkeys.
- [Hotkey check uses plain squares only](backlog/hotkeys-plain-squares.md): A taken gun should fill its key when the plain squares are empty; today Ctrl and Alt also block it. Low value, waits on tokens.
- [Inventory translation](backlog/inventory-translation.md): Translate DF items and DRLA gear both ways.
- [Ammunition system](backlog/ammunition-system.md): Add material-tiered ammo as real inventory items.
- [Auriel's Shield as a ring](backlog/auriels-shield-ring.md): Quest reward without shields; very low priority.
- [Shield support](backlog/shield-support.md): Shields are removed for now; plan how they work in Doom.
- [Armor as damage reduction](backlog/armor-damage-reduction.md): Card ready; approved formula and table (owner, 2026-11-27).
- [Physical resistance from Frost](backlog/physical-resistance.md): Card ready; Frost sources at 1/5, cap 25%.
- [Damage types and resistances](backlog/damage-types-and-resistances.md): Card ready; Thermal, Shock, Poison, Magic, Physical mapping.
- [Relabel Fire as Thermal](backlog/thermal-relabel.md): Card ready; player-facing Fire damage and resistance become Thermal.
- [Revisit area-level armor](backlog/area-level-armor-revisit.md): Monsters ideally deal the same damage at any level; later.
- [What DRLA armor does](backlog/drla-armor-role.md): Decide its role beside Daggerfall armor.
- [Energy cells are hard to find](backlog/energy-cell-scarcity.md): Cell pickups become other ammo outside jackpots, 20% kept (owner, 2026-11-26).
- [Shop salvage lots](backlog/shop-salvage-lots.md): Shop lots from the nearest dungeon's genome. Later.
- [Area loot identity](backlog/area-loot-identity.md): Fixed per-dungeon lean on which kinds of gear drop. Never changes tier odds or fixed loot.
- [Better floor gun label](backlog/floor-gun-label.md): Plain Doom name shows for a few frames before Daggerfall's; revisit (owner, 2026-11-26).
- [DRLA recipes as Daggerfall rewards](backlog/drla-recipes-as-daggerfall-rewards.md): Make PDA recipes an item Daggerfall can award, only when DRLA is loaded.
- [Hotkey clothing](backlog/hotkey-clothing.md): Allow clothing on hotkeys later.
- [DRLA rarity tiers](backlog/drla-rarity-tiers.md): Five tiers, rarer per weapon in each tier. Proposal needs the owner's yes.
- [DRLA drops from a fixed Daggerfall seed](backlog/drla-fixed-drop-seed.md): Same drop every rebuild, so drops need no storage. Waits on the lightweight location record.
- [Doom weapons have a Daggerfall material](backlog/doom-weapon-materials.md): Material metadata on Doom weapons, rolled with the approved odds.
- [Weapon material damage bonus](backlog/weapon-material-damage-bonus.md): Daggerfall's hit chance bonus becomes a damage modifier, through the existing damage bonus path.
- [Weapon damage bonus coverage test](backlog/weapon-damage-bonus-coverage-test.md): Check every weapon's direct and indirect damage gets the bonus. Part of mod compatibility checks.
- [Area level replaces player level](backlog/area-level-replaces-player-level.md): Scale by area and reroll Daedric results.
- [Grid inventory (shelved by owner, 2026-11-22)](backlog/grid-inventory.md): Diablo-style inventory grid. Shelved.
- [Prepare gun colours ahead of time (on hold)](backlog/tint-prefetch.md): On hold while the gun colour system is rebuilt.

## Collision and combat polish

- [More guns like the Triad Cannon (medium priority)](backlog/triad-cannon-style-guns.md): impressive missile barrages and ROTT-style weirdness.
- [Remaining collision mismatches](backlog/remaining-collision-mismatches.md): Reduce false walls and openings in parity tests.
- [45-degree refit fix](backlog/collision-45-degree-refit.md): Make the angled refit succeed on 45-degree staircases. Needs the metric.
- [Other collision improvement ideas](backlog/collision-improvement-ideas.md): Dual contouring, split at stacked conflicts, adaptive cells, posts, steep slopes, towns, and more.
- [Weapon collision with the Daggerfall mesh](backlog/weapon-collision-with-the-daggerfall-mesh.md): Make shots hit the visible mesh.
- [Monsters at doors](backlog/monsters-at-doors.md): Decide door opening and oversized monster behavior.
- [Locked doors with Daggerfall's requirements](backlog/locked-doors-with-daggerfalls-requirements.md): Use DF's real lock data and rules in Doom.
- [Doors that swing in both directions](backlog/doors-that-swing-in-both-directions.md): Experiment with two-way swinging doors.

## Magic

- [Soul Bound guns: forced enchantments (very low priority)](backlog/soulbound-gun-forced-enchantments.md): Some souls force Potent Vs or Low Damage Vs onto a gun, where they do nothing; propose same-quality replacements. Needs the owner's yes.
- [Open and Lock](backlog/magic-open-and-lock.md): After the lockpicking work is finished; check first.
- [Mark and Recall](backlog/magic-mark-and-recall.md): Daggerfall's own Mark and Recall for initial release (card in refinement: `work/refinement/magic-02-mark-and-recall.md`); 12 places are a future idea (owner, 2026-12-04).
- [Fractional magicka](backlog/fractional-magicka.md): Costs under one point for big packs; fraction carry for now.
- [Damage magic rework](backlog/damage-magic-rework.md): designed (Schism and Walpurgis spells, formula decided); not a high priority. Mapping proposal card: `work/refinement/magic-04-damage-spells-proposal.md` (owner, 2026-12-04).
- [Enemy-class enchantments](backlog/magic-enemy-class-enchantments.md): Potent Vs, Low Damage Vs, Health Leech, Vampiric, Ring of Namira; waits on enemy tagging.
- [Artifact guns](backlog/artifact-guns.md): Propose thematic daedric gun variants for Daggerfall's artifacts (owner, 2026-12-12).
- [Strike artifacts](backlog/magic-strike-artifacts.md): Mace of Molag Bal, Mehrunes' Razor, Wabbajack; waits on Cast When Strikes.
- [Lycanthropy and vampirism](backlog/lycanthropy-and-vampirism.md): Whole conditions and beast forms; needs owner design.
- [Enchantment gap analysis](backlog/enchantment-gap-analysis.md): Review every enchantment against Doomerfall (owner, 2026-11-27).
- [Enchantment drawbacks](backlog/magic-enchantment-drawbacks.md): Item Deteriorates, User Takes Damage, Extra Weight, Weakens Armor; later.
- [Soul Bound](backlog/magic-soul-bound.md): Bind trapped souls into items; a broken item releases its creature in Doom.
- [How fast damage spells can be cast (low priority)](backlog/spell-recast-speed.md): Only the cast animation limits casting today.

## Before initial release

- [Daggerfall skills in Doom](backlog/skills-in-doom.md): Owner decisions: new gun skills, perks at 25/50/75/100, Jumping. In discussion.
- [Rename Automatics to "Automatic Weapons"](backlog/automatic-weapons-label.md): Player-facing label (owner, 2026-11-26).
- [Review Willpower's Daggerfall effects](backlog/willpower-effects-review.md): Magic resist saving throws and others still work (owner, 2026-11-26).
- [Rethink Agility dodging](backlog/agility-dodge-rethink.md): The 15% evasion probably should not stay in its current form (owner, 2026-11-27).
- [Dodging skill in Doom](backlog/dodging-skill.md): Needs a Doom definition, or removal (owner, 2026-11-26).
- [DRLAX extended classes in the skill tree](backlog/drlax-classes-skill-tree.md): Revisit DRLAX classes for skills and perks (owner, 2026-11-26).
- [Projectile shotguns get extra pellets](backlog/projectile-shotgun-pellets.md): Hard to code; later.
- [Nanomachic Rifle mode](backlog/nanomachic-rifle-mode.md): Rifle in M14 mode; very low priority.
- [Original weapon skills in Doom](backlog/original-weapon-skills.md): Short Blade, Long Blade, Axe, Blunt, Archery stay; make them work.
- [Brutal Doom and a melee mod](backlog/brutal-melee-mods.md): Later, after mod compatibility research.
- [Guns off option](backlog/guns-off-option.md): An option to turn guns off, medieval-themed only (owner, 2026-11-26). Later.
- [Mod compatibility research](backlog/mod-compatibility-research.md): Specialist reviews history; new mods' weapons work with Daggerfall systems.
- [Release packaging](backlog/release-packaging.md): One command builds and packages a release, pk3s included. For initial release; card ready.
- [True attribute bonuses on character creation](backlog/creation-attribute-bonuses.md): Show Doomerfall's real bonuses; undo the temporary hiding. Low priority.
- [Player installation guide](backlog/player-install-guide.md): Deferred until ready to send to players; card ready.
- [Player manual](backlog/player-manual.md): Started at `manual.md` with HP; a specialist task decides its full scope.
- [Final Doom class and difficulty for New Game](backlog/full-daggerfall-new-game-flow.md): Replace the temporary prompt and fixed class.
- [Doom monsters block fast travel](backlog/doom-monsters-block-fast-travel.md): Decide whether and how nearby Doom monsters block travel.
- [Strong boss leaders and young titans](backlog/boss-leaders.md): Weak leaders with huge escorts; titans below area level 20 as rare surprises. Card ready.
- [Underwater enemy markers (on hold)](backlog/underwater-markers.md): Only underwater-capable monsters there. Low priority; card ready.
- [Improve the random enemy roster](backlog/improve-the-random-enemy-roster.md): Weight or tier the uniform random roster.
- [Random or deterministic options](backlog/random-or-deterministic-options.md): Checkboxes for random loot and random encounter theming. Deterministic is the default.
- [Quest targets in mook packs](backlog/quest-targets-in-mook-packs.md): Decide how quest targets map onto packs.
- [Quest packs steal points](backlog/quest-packs-steal-points.md): Quest placements take points from neighbours for bigger packs and high-point leaders.
- [Decorative corpses](backlog/decorative-corpses.md): Rare gene for zero-point corpses, such as the losing side of a finished Civil War.
- [Handle Arch-vile resurrection](backlog/arch-vile-resurrection.md): Research how revived mooks affect saves and quests, then propose handling.
- [Monster mix on stock Doom maps](backlog/monster-mix-on-stock-doom-maps.md): DRLA only for now. Decide later how stock maps mix DRLA and Colourful Hell.
- [Oblivion Portals](backlog/oblivion-portals.md): Portals that lead to Doom and custom WAD maps.

## After initial release

- [Magic effects on enemies](backlog/magic-effects-on-enemies.md): Pacify and Charm, Paralyze, Soul Trap, Ranged Attack Suppression, Detect; not an initial release target (owner, 2026-12-04).
- [Artifacts that spawn friendly monsters](backlog/friendly-monster-artifacts.md): Sanguine Rose and Skull of Corruption; no friendly monster system exists. Not soon (owner, 2026-12-04).

- [Revisit damage and resistances](backlog/revisit-damage-and-resistances.md): Rework how DRLA, Schism and DF damage rules combine; map damage types (Schism freeze, lightning) to DF elements; generic freezing.
- [Greater NPC bot variety](backlog/greater-npc-bot-variety.md): Add bot types for guards and classes.
- [Status effects on mooks](backlog/status-effects-on-mooks.md): Extend DF status effects to Doom mooks.
- [Should open doors block monster sight?](backlog/should-open-doors-block-monster-sight.md): Decide whether to match DF's door sight rule.
- [Texture pack sharing](backlog/texture-pack-sharing.md): Daggerfall unpacks .dfmod textures to PNGs Doom reads (owner, 2026-11-27).
- [Support texture packs and lighting mods](backlog/support-texture-packs-and-lighting-mods.md): Carry DF visual mods into the converter.
- [Consider moving to Markplane](backlog/markplane-port.md): A free tool for tracking work in markdown files; needs our files converted.

## Late development polish

- [Review native Doom monster drops](backlog/review-native-doom-monster-drops.md): Doom monsters keep native drops for now. Decide later whether to keep them.
- [Convert Daggerfall Save](backlog/convert-daggerfall-save.md): Menu entry that loads a plain Daggerfall save, with a pistol and ammo. Low priority.
- [Graceful save and load screen](backlog/graceful-save-and-load-screen.md): Stop showing "paused" during saves and loads.
- [Spell Breaker becomes a ring](backlog/spellbreaker-ring.md): the quest artifact shield turns into a ring while shields are out.
- [Report triage](backlog/report-triage.md): agent-report questions and oversights are not being triaged (93 files, 318 items); triage them and make it routine.
- [Horseback riding](backlog/horseback-riding.md): riding a horse or cart changes Doom movement; effects, speeds and mounted combat open.
- [Non-DRLA gun tiers](backlog/non-drla-gun-tiers.md): shops tier other mods' guns by WeaponValues.txt's inferred tiers for now; re-review whether a real DPS tier is wanted.
- [HUD powerup timers](backlog/hud-powerup-timers.md): revisit showing powerup timers after the HUD rework
- [Quests: what is still owed](backlog/quests-full-version.md): everything the bare-bones quest pass stubs or skips.
- [Outdoor mook packs](backlog/outdoor-mook-packs.md): exterior encounters and quest ambushes use real packs; not built (one-Imp stand-in for quests). (owner, 2026-11-28)
- [Remove the Agitating Revenant from spawns](backlog/remove-agitating-revenant.md): medium priority, Sonnet (owner, 2026-11-28).
- [Bug: sleeping enemies](backlog/sleeping-enemies-bug.md): medium priority; save backed up (owner, 2026-11-28).
- [Every door leaves the dungeon or building](backlog/every-door-exits.md): medium priority; Sonnet investigates and fixes, Opus reviews the code (owner, 2026-11-28).
- [Exact collision: player and monster effects](backlog/exact-collision-gameplay-effects.md): slopes and limits once collision matches the models; separate from the converter. (owner, 2026-12-02)
- [Support all Walpurgis and Schism weapons](backlog/walpurgis-schism-weapons.md): every weapon from both mods, later; Schism wins where graphics are shared.
- [Aeons of Death support](backlog/aeons-of-death-support.md): add Aeons of Death support; scope (weapons, monsters or both) open. (owner, 2026-12-04)
- [Spell Resistance and Absorption vs monster attacks](backlog/magic-vs-monster-attacks.md): not for now; double-counting and magicka restore concerns.
- [Schism and Walpurgis monsters in armies](backlog/schism-walpurgis-monsters.md): later; armies keep today's monsters for now.
- [Remove all sources of Doom armor](backlog/remove-doom-armor.md): Doom armor is non-functional; remove pickups, drops, stock and kit.
- [Town cache version key](backlog/town-cache-version-key.md): pre-release; rebuild cached places when the converter changes.
- [Sinking-floor traps recheck](backlog/sinking-floor-traps.md): check with the exact-shape converter.
- [Spent casings from DRLA guns](backlog/drla-gun-casings.md): later; eject Schism's brass and shells from DRLA ballistic guns, capped on the floor.
- [Lingering world gun smoke](backlog/world-gun-smoke.md): fairly high (smoke work), after the weapon plume; faint puffs left in the world that build up with sustained fire.
- [Rising weapon smoke plume](backlog/weapon-smoke-plume.md): later; screen-space smoke from each barrel that trails when barrels spin or the player turns/moves.
- [Rename materials: Moonstone, Dwemer, Orichalcum](backlog/rename-materials.md): card filled out, ready for todo if the owner decides to do it.
- [Weapon heat and heat shimmer](backlog/weapon-heat-shimmer.md): test build with presets made (2026-12-09); waiting on the owner's picks (cap, cooling, max heat), then metal-mask heat sources.
- [Weapon cook-off](backlog/weapon-cook-off.md): magazine-fed guns fire off their magazine at about 200 heat; needs the heat model; threshold and behaviour open.
- [Soul Bound forced powers on guns](backlog/soulbound-forced-gun-powers.md): some souls force a power that does nothing on a gun; leave, drop it, or don't offer those souls.
- [Monsters on moving platforms get stuck](backlog/moving-platform-monsters.md): leaders and escorts placed on platforms that move after load; owner doesn't care for now.
- [Skills for the Duke 2 Rifle and Mother-in-Law](backlog/duke2-mother-in-law-skills.md): card complete; extremely low priority.
