# Backlog

Drafts waiting for approval, then work that needs owner input or depends on unfinished work. **Automated loops never take work from this index or `work/backlog/`.**

One line per file in `work/refinement/` and `work/backlog/`. Each backlog file starts with what the item is waiting on. To add an item, write its file (`work/product-owner.md`, "Writing cards") and run `python scripts/tracking/tracking.py lists`.

**MVP.** The MVP target is that the player can run around the world, kill enemies, enter and exit towns, use the fast travel menu, and do other basic things. Position sync, the fast travel menu, and synchronized saving and loading are in `work/todo.md`. Everything in this section is required before MVP is complete. Items come after the others and depend on the inventory menu.

**NPCs.** The initial scope is stationary and passive NPCs, including wanderers, that follow Daggerfall's rules on being killed (owner, 2026-11-23). Each interaction is its own task.

<!-- Written by scripts/tracking/tracking.py from here down. Do not edit: change the item's own file. -->

## Waiting for your approval

- [Monster hits use Daggerfall's resistances by damage type](refinement/armor-01-damage-types.md): Draft, not approved. Priority: high (proposed). Model: opus. Lane: `armor` 01. (**high**)
- [Towns and dungeons you've already visited get converter fixes](refinement/town-cache-version-key.md): rebuild saved town and dungeon maps when the converter that made them has changed. (**high**)
- [Approved cards can go to todo without a lane: work/queue/unlaned](refinement/tracking-unlaned-todo.md): a new todo folder, `work/queue/unlaned/`, holds owner-approved cards that have no lane yet; FlowCards' Todo sends cards there, and the orchestrator picks each one's lane and model. (**high**)
- [Enemies without blood don't bleed](refinement/ammotypes-10-enemies-without-blood.md): skeletons, machines and the like take no bleeding damage. (**medium**)
- [Doomerfall's starting settings apply once, then the player's own choice persists](refinement/launcher-first-run-settings.md): Draft, not approved. Model: opus. Lane: `launcher` 03. Depends on nothing. (**medium**)
- [Doom pauses when the player alt-tabs, as UZDoom does](refinement/launcher-pause-in-background.md): Draft, not approved. Model: opus. Lane: `launcher` 04. Depends on nothing; can run after or beside `launcher` 03. (**medium**)
- [Townspeople find their way on the real map](refinement/townspeople-06-paths-on-the-real-map.md): Draft, not approved. Priority: medium (proposed). Model: opus. Lane: `townspeople` 06, after 05. (**medium**)
- [Attribute descriptions are too small](refinement/attribute-descriptions-text-size.md): the attribute description text is much smaller than it needs to be; make it bigger.
- [Heat 02: a heat personality for every gun (proposal)](refinement/heat-02-per-gun-heat-values.md): **Status:** proposal for the owner (2026-12-10), fourth revision. Nothing is built. Every value is Claude's proposal unless it is marked "owner". Follows `work/backlog/weapon-heat-shimmer.md` and the 2026-12-09 build ...
- [Gameplay mutators: "Enable Special Ammo" and "Enable Weapon Materials"](refinement/mutators-special-ammo-and-materials.md): two new options in the Gameplay Mutators menu, to turn special ammo and weapon materials on or off.
- [Muzzle sparks from flash attach points (prototype)](refinement/muzzle-sparks.md): **Priority:** not approved; refine very soon (owner, 2026-12-09). **Model:** opus. Build goes back to the flash-layers session (branch `material-tint-f14`).
- [Player collision that fits Daggerfall maps, on Daggerfall maps only](refinement/playercollision-01.daggerfall-map-player-collision.md): > **Sent back** by the manager, 2026-12-04. Branch `agent/playercollision-20261204-200853` (commit a94241bb + notes), notes `work/notes/20261204-200853.md`, demo ...
- [Silver ammo hits some enemies much harder](refinement/silver-ammo-enemy-bonus.md): Draft, not approved. Waiting on the owner: which enemies, and how big the bonus is. The size needs a number before this goes to todo. **Model:** opus.
- [Town collision: why didn't anything catch these? (architecture audit)](refinement/towncollision-01-architecture-audit.md): report only. Find out why a building with no collision and buildings with sky-high collision got through without any check catching them.
- [Townspeople stand at the edge of the road, not in the middle](refinement/townspeople-standing-spots-off-the-road.md): when townspeople pick a spot to loiter, stand or gather, choose the edge of the path or off it, not the middle of a road.
- [Character creation's sound follows Doom's volume settings](refinement/creation-sound-follows-doom-volume.md): Draft, not approved. Model: opus. Lane: `launcher` 05. Depends on nothing. (**medium-low**)
- [Townspeople climb or open a door when there's no other way](refinement/townspeople-07-climb-and-open-doors.md): Draft, not approved. Priority: medium-low (proposed). Model: opus. Lane: `townspeople` 07, after 06. (**medium-low**)
- [Cell bars in Privateer's Hold don't stop you](refinement/privateers-hold-bars-no-collision.md): Draft, not approved. Priority: low (owner, 2026-12-06). Model: opus. Lane: `dungeonair` 02. (**low**)
- [Ammo hits look different](refinement/ammotypes-06-hit-effects.md): each ammo's hit looks like its material. F14 proposes the effects first. (**critical**, on hold: F14 is working on proposals for the owner to look at)
- [Dwemer ammo kicks](refinement/ammotypes-09-dwemer-recoil.md): Dwemer shells and bullets kick the view up 2 degrees more than normal, less on guns that fire fast. (on hold: the owner wants this done later (2026-12-13))
- [The new shells work in shotguns that fire projectiles](refinement/ammotypes-11-projectile-shotguns.md): the Marathon Shotguns and others ignore the new shells and only get a plain damage bonus. (on hold: the owner will look at it later (2026-12-14))
- [Test rooms for every monster and boss](refinement/test-saves-monster-rooms.md): Draft, on hold, not approved. Model: opus. (on hold: until more of the game is finished, because the saves could go out of date (owner, 2026-12-13))
- [Test saves for each quest type and main quest stage](refinement/test-saves-quests.md): Draft, on hold, not approved. Model: opus. (on hold: until more of the game is finished, because the saves could go out of date (owner, 2026-12-13))
- [Town collision: fix the Gothway Garden buildings, and a test that catches it](refinement/towncollision-02-fix-and-test.md): fix the building with no collision and the two with sky-high collision in Gothway Garden, and add a test that would catch this. (on hold: waits for the architecture audit, `towncollision` 01.)
- [Old kill and pickup records never break the game](refinement/savefallback-02-stale-records-safe.md): after an update, records of what the player killed and took may point at monsters and items that changed or no longer exist; make sure that never breaks the game. (**very low**, on hold: as worded, this card is dangerous: its goal is too broad and underspecified, and agents given goals like that break things (owner, 2026-12-14). On hold for now.)

## Engine bridge

- [Turn off Daggerfall's 3D simulation](backlog/turn-off-daggerfalls-3d-simulation.md): Run DFU logic and 2D UI without its 3D world.

## MVP

- [Rotating walk-on trapdoors (axis 10)](backlog/axis10-trapdoors.md): Find how classic Daggerfall turns them. Not now.
- [Remove the city return freeze](backlog/city-return-freeze.md): Returning to the City of Daggerfall still freezes for about 1.2 s.
- [Decide how Doom item weights are determined](backlog/doom-item-weights.md): Replace the default weight once Doom items live in Daggerfall's inventory.
- [Moonstone and Mithril ammo are quiet](backlog/elven-ammo-quiet.md): Silent on one-shot kills, and `reduced_noise` halves aggro and gun volume.
- [First visit to an unconverted dungeon is too slow](backlog/first-dungeon-visit-speed.md): 7-47 s converting on first visit; revisit (owner, 2026-11-27).
- [Guard behavior and pathfinding](backlog/guard-behavior-and-pathfinding.md): (delayed indefinitely) Do not raise. Owner, 2026-11-24.
- [Guard variety](backlog/guard-variety.md): More kinds of Doom guards than one Doomguy bot type.
- [Lightweight location record (replaces location ledger cards 2-3)](backlog/location-record.md): Rebuild places from the seed and store only dead, wounded and awake mooks, used-up things and doors, in one Daggerfall copy. Replaces location ledger cards 2-3.
- [Check whether the magic rework hits potions](backlog/magic-rework-potions.md): (before release) Waits on the magic rework; potion and healing HP restoration must end up 3x.
- [Megasphere gives max HP plus 100](backlog/megasphere-max-plus-100.md): Daggerfall max + 100 instead of 200. Future.
- [Perks screen with perk toggles](backlog/perks-screen.md): Players open a perks screen and can turn their perks off if they wish.
- [Persistent Info toggle](backlog/persistent-info-toggle.md): (on hold) On hold until play-tested.
- [Place record can be lost: door locks and taken pickups reset; queued record dropped at start](backlog/place-record-resets.md): Locks and taken pickups reset; queued record dropped at start. Owner to check.
- [Quest reward scaling](backlog/quest-reward-scaling.md): Future design for how quest rewards scale.
- [Rebuild load: a save survives a broken Doom snapshot](backlog/rebuild-load.md): A save survives a broken Doom snapshot by rebuilding from Daggerfall's ledger. Stage 4 of the location state plan.
- [Revisit languages](backlog/revisit-languages.md): The nine monster languages are removed for now (their slots hold the gun skills). Maybe re-add them later.
- [Save size and load time at slaughter scale](backlog/save-size-and-load-time.md): Measure load time with many cleared dungeons; segment world facts only if needed.
- [Run the trapdoor checks on every dungeon](backlog/run-all-trapdoors.md): Full run across all dungeons. Not now (owner, 2026-11-24). (**low**)
- [Make some billboard flats solid](backlog/solid-flats.md): Deferred indefinitely (owner, 2026-12-10). (**low**)
- [Untaken pickups should not be stored in the place record (low priority)](backlog/untaken-pickups-record.md): Store only taken ones; low priority. (**low**)
- [Avoid Death: 10% or 30% HP](backlog/avoid-death-hp.md): Stays 10%; parked (owner, 2026-12-10). (**extremely low**)
- [Crowd spell gold price as Daggerfall](backlog/crowd-spell-gold-price.md): Price from magicka cost (owner, 2026-12-10). (**extremely low**)

## NPCs

- [Hostile NPC sprites](backlog/hostile-npc-sprites.md): Choose visuals for NPCs that fight.
- [NPC quest givers](backlog/npc-quest-givers.md): Run real quest offers and turn-ins.
- [NPC self defense with one Doom bot](backlog/npc-self-defense-doom-bot.md): Hostile NPCs use one bot template.
- [NPC shops and services](backlog/npc-shops-and-services.md): Open real trade and service windows.
- [Quests: what is still owed after the bare-bones pass](backlog/quests-full-version.md): What the basic quest stand-ins left out, and the quests still stuck. Also listed under Late development polish: everything the bare-bones quest pass stubs or skips.
- [Talk to stationary NPCs](backlog/talk-to-stationary-npcs.md): Interact opens Daggerfall's real talk window.

## Overworld and towns

- [Distant town view](backlog/distant-town-view.md): Show real towns from outside their playable area.
- [Hidden world streaming radius follows Doom's loaded area](backlog/hidden-world-radius.md): Follow Doom's loaded area; compatible with distant LODs.
- [Overworld area level](backlog/overworld-area-level.md): Whether the wilderness inherits a level bonus from its area or nearby places. Needs a chat.
- [Overworld monsters outside the loaded window](backlog/overworld-monsters-outside-the-loaded-window.md): Decide their fate off-window. On hold.
- [Reach Daggerfall's outdoor loot piles from Doom](backlog/reach-exterior-piles.md): List piles dropped outdoors in Doom and let the player take them.
- [Revisit performance of generating fresh cities](backlog/revisit-performance-of-generating-fresh-cities.md): Profile and reduce 5 to 7 second conversions.
- [Ship boarding lands the player in the water, not on deck](backlog/ship-boarding.md): Boarding either ship puts the player at water level, not on deck; the travel event carries no height.
- [Town gates follow day and night](backlog/town-gates-follow-day-and-night.md): Gates follow Daggerfall's time cycle.
- [Footsteps while riding and on dirt floors](backlog/footsteps-riding-and-dirt.md): No walking steps mounted; soft steps on dirt floors. (**low**)
- [Identify and sort problem location groups](backlog/identify-and-sort-problem-location-groups.md): List and rank locations that do not fit one map. (**low**)
- [Weather from a fixed seed](backlog/weather-fixed-seed.md): Same climate and day, same weather. (**low**)

## Dungeons

- [Audit and fix dungeons](backlog/audit-and-fix-dungeons.md): Convert main quest and sample dungeons, fix breakage.
- [Climbing, levitation, and steep surfaces](backlog/climbing-levitation-and-steep-surfaces.md): Match DF slope limits and climbing on steep surfaces. Levitate is built.
- [Dungeon actions: cast spell (type 9)](backlog/dungeon-action-cast-spell.md): Type 9 only logs today.
- [Dungeon actions: dialogue on NPC flats (type 29)](backlog/dungeon-action-dialogue.md): Type 29 on 79 NPC flats only logs today.
- [Dungeon actions: door info text (type 99)](backlog/dungeon-action-door-text.md): Type 99 on 120 castle doors. Needs an owner answer on angering guards.
- [Dungeon actions: drain magicka (type 28)](backlog/dungeon-action-drain-magicka.md): Type 28 only logs today.
- [Dungeon actions: trap damage and poison (types 21-27)](backlog/dungeon-action-traps.md): Types 21-27 hurt and poison only log today.
- [Exhaustion rework](backlog/exhaustion-rework.md): Slow and collapse instead of passing out or dying.
- [Investigate sealed 5-block graveyards](backlog/investigate-sealed-5-block-graveyards.md): Check two dungeons with disconnected blocks.
- [Support main quest dungeon quest steps](backlog/support-main-quest-dungeon-quest-steps.md): Reverse engineer and support their quest steps.

## Inventory

- [Revisit armor DR depending on area level](backlog/area-level-armor-revisit.md): Monsters ideally deal the same damage at any level; later.
- [Area level replaces player level](backlog/area-level-replaces-player-level.md): Scale by area and reroll Daedric results.
- [Area loot identity](backlog/area-loot-identity.md): Fixed per-dungeon lean on which kinds of gear drop. Never changes tier odds or fixed loot.
- [Doom weapon equipping and hotkeys](backlog/doom-weapon-equipping-and-hotkeys.md): Assign Doom weapons, items, and spells to hotkeys.
- [What DRLA armor does](backlog/drla-armor-role.md): Decide its role beside Daggerfall armor.
- [DRLA drops from a fixed Daggerfall seed](backlog/drla-fixed-drop-seed.md): Same drop every rebuild, so drops need no storage. Waits on the lightweight location record.
- [DRLA rarity tiers for Doom weapon loot](backlog/drla-rarity-tiers.md): Five tiers, rarer per weapon in each tier. Proposal needs the owner's yes.
- [DRLA recipes as Daggerfall rewards](backlog/drla-recipes-as-daggerfall-rewards.md): Make PDA recipes an item Daggerfall can award, only when DRLA is loaded.
- [Energy cells are hard to find](backlog/energy-cell-scarcity.md): Cell pickups become other ammo outside jackpots, 20% kept (owner, 2026-11-26).
- [Better floor gun label](backlog/floor-gun-label.md): Plain Doom name shows for a few frames before Daggerfall's; revisit (owner, 2026-11-26).
- [Grid inventory (shelved by owner, 2026-11-22)](backlog/grid-inventory.md): Diablo-style inventory grid. Shelved.
- [Hotkey clothing](backlog/hotkey-clothing.md): Allow clothing on hotkeys later.
- [Hotkey check uses plain squares only](backlog/hotkeys-plain-squares.md): A taken gun should fill its key when the plain squares are empty; today Ctrl and Alt also block it. Low value, waits on tokens.
- [Inventory translation](backlog/inventory-translation.md): Translate DF items and DRLA gear both ways.
- [Rethink the inventory window](backlog/rethink-inventory.md): Daggerfall's tabs fit Doom gear poorly. Design chat with the owner first.
- [Shield support](backlog/shield-support.md): Shields are removed for now; plan how they work in Doom.
- [Shop salvage lots from the nearest dungeon](backlog/shop-salvage-lots.md): Shop lots from the nearest dungeon's genome. Later.
- [Skyrim-style UI, with SWF support in both engines](backlog/skyrimify-ui.md): Restyle menus after Skyrim; SWF support in both engines (owner, 2026-11-27).
- [Prepare gun colours when a save loads and when a gun arrives unseen](backlog/tint-prefetch.md): (on hold) On hold while the gun colour system is rebuilt.
- [Test that every weapon's damage gets the player's bonus (mod compatibility check)](backlog/weapon-damage-bonus-coverage-test.md): Check every weapon's direct and indirect damage gets the bonus. Part of mod compatibility checks.
- [Auriel's Shield becomes a ring (very low priority)](backlog/auriels-shield-ring.md): Quest reward without shields; very low priority. (**very low**)

## Collision and combat polish

- [More guns like the Triad Cannon](backlog/triad-cannon-style-guns.md): impressive missile barrages and ROTT-style weirdness. (**medium**)
- [Make the angled refit succeed on 45-degree walls](backlog/collision-45-degree-refit.md): Make the angled refit succeed on 45-degree staircases. Needs the metric.
- [Other collision improvement ideas](backlog/collision-improvement-ideas.md): Dual contouring, split at stacked conflicts, adaptive cells, posts, steep slopes, towns, and more.
- [Doors that swing in both directions](backlog/doors-that-swing-in-both-directions.md): Experiment with two-way swinging doors.
- [Locked doors with Daggerfall's requirements](backlog/locked-doors-with-daggerfalls-requirements.md): Use DF's real lock data and rules in Doom.
- [Monsters at doors](backlog/monsters-at-doors.md): Decide door opening and oversized monster behavior.
- [Remaining collision mismatches](backlog/remaining-collision-mismatches.md): Reduce false walls and openings in parity tests.
- [Weapon collision with the Daggerfall mesh](backlog/weapon-collision-with-the-daggerfall-mesh.md): Make shots hit the visible mesh.

## Magic

- [Artifact guns](backlog/artifact-guns.md): Propose thematic daedric gun variants for Daggerfall's artifacts (owner, 2026-12-12).
- [Damage magic rework](backlog/damage-magic-rework.md): designed (Schism and Walpurgis spells, formula decided); not a high priority. Mapping proposal: `work/notes/20261212-damage-spells-mapping-proposal.md` (owner, 2026-12-04).
- [Gap analysis of enchantments](backlog/enchantment-gap-analysis.md): Review every enchantment against Doomerfall (owner, 2026-11-27).
- [Fractional magicka](backlog/fractional-magicka.md): Costs under one point for big packs; fraction carry for now.
- [Lycanthropy and vampirism](backlog/lycanthropy-and-vampirism.md): Whole conditions and beast forms; needs owner design.
- [Magic: enchantment drawbacks](backlog/magic-enchantment-drawbacks.md): Item Deteriorates, User Takes Damage, Extra Weight, Weakens Armor; later.
- [Magic: enemy-class enchantments](backlog/magic-enemy-class-enchantments.md): Potent Vs, Low Damage Vs, Health Leech, Vampiric, Ring of Namira; waits on enemy tagging.
- [Magic: Open and Lock](backlog/magic-open-and-lock.md): After the lockpicking work is finished; check first.
- [Magic: Soul Bound](backlog/magic-soul-bound.md): Bind trapped souls into items; a broken item releases its creature in Doom.
- [Magic: strike artifacts](backlog/magic-strike-artifacts.md): Mace of Molag Bal, Mehrunes' Razor, Wabbajack; waits on Cast When Strikes.
- [How fast damage spells can be cast](backlog/spell-recast-speed.md): Only the cast animation limits casting today. (**low**)
- [Soul Bound guns: replace the forced enchantments that do nothing](backlog/soulbound-gun-forced-enchantments.md): Some souls force Potent Vs or Low Damage Vs onto a gun, where they do nothing; propose same-quality replacements. Needs the owner's yes. (**very low**)

## Before initial release

- [Rename the Automatics skill to "Automatic Weapons"](backlog/automatic-weapons-label.md): Player-facing label (owner, 2026-11-26).
- [Strong boss leaders, and titans below area level 20 as rare surprises](backlog/boss-leaders.md): Weak leaders with huge escorts; titans below area level 20 as rare surprises. Card ready.
- [Brutal Doom and a melee combat mod](backlog/brutal-melee-mods.md): Later, after mod compatibility research.
- [Decorative corpses](backlog/decorative-corpses.md): Rare gene for zero-point corpses, such as the losing side of a finished Civil War.
- [Dodging skill in Doom](backlog/dodging-skill.md): Needs a Doom definition, or removal (owner, 2026-11-26).
- [Doom monsters block fast travel](backlog/doom-monsters-block-fast-travel.md): Decide whether and how nearby Doom monsters block travel.
- [DRLAX extended classes in the skill tree](backlog/drlax-classes-skill-tree.md): Revisit DRLAX classes for skills and perks (owner, 2026-11-26).
- [Final Doom class and difficulty for New Game](backlog/full-daggerfall-new-game-flow.md): Replace the temporary prompt and fixed class.
- [Guns off option](backlog/guns-off-option.md): An option to turn guns off, medieval-themed only (owner, 2026-11-26). Later.
- [Improve the random enemy roster](backlog/improve-the-random-enemy-roster.md): Weight or tier the uniform random roster.
- [Mod compatibility research (specialist)](backlog/mod-compatibility-research.md): Specialist reviews history; new mods' weapons work with Daggerfall systems.
- [Monster mix on stock Doom maps](backlog/monster-mix-on-stock-doom-maps.md): DRLA only for now. Decide later how stock maps mix DRLA and Colourful Hell.
- [Oblivion Portals](backlog/oblivion-portals.md): Portals that lead to Doom and custom WAD maps.
- [Original weapon skills in Doom](backlog/original-weapon-skills.md): Short Blade, Long Blade, Axe, Blunt, Archery stay; make them work.
- [Player installation guide](backlog/player-install-guide.md): Deferred until ready to send to players; card ready.
- [Player manual (specialist)](backlog/player-manual.md): Started at `manual.md` with HP; a specialist task decides its full scope.
- [Projectile shotguns get the extra pellets](backlog/projectile-shotgun-pellets.md): Hard to code; later.
- [Quest packs steal points](backlog/quest-packs-steal-points.md): Quest placements take points from neighbours for bigger packs and high-point leaders.
- [Quest targets in mook packs](backlog/quest-targets-in-mook-packs.md): Decide how quest targets map onto packs.
- [Random or deterministic options for loot and encounter theming](backlog/random-or-deterministic-options.md): Checkboxes for random loot and random encounter theming. Deterministic is the default.
- [Make a release: package everything](backlog/release-packaging.md): One command builds and packages a release, pk3s included. For initial release; card ready.
- [Daggerfall skills in Doom](backlog/skills-in-doom.md): Owner decisions: new gun skills, perks at 25/50/75/100, Jumping. In discussion.
- [Review Willpower's Daggerfall effects](backlog/willpower-effects-review.md): Magic resist saving throws and others still work (owner, 2026-11-26).
- [Show Doomerfall's true attribute bonuses on character creation](backlog/creation-attribute-bonuses.md): Show Doomerfall's real bonuses; undo the temporary hiding. Low priority. (**low**)
- [Underwater enemy markers spawn only underwater-capable monsters](backlog/underwater-markers.md): (on hold) Only underwater-capable monsters there. Low priority; card ready. (**low**)
- [Nanomachic Armament Generator as a Rifle in M14 mode (very low priority)](backlog/nanomachic-rifle-mode.md): Rifle in M14 mode; very low priority. (**very low**)

## After initial release

- [Ammo types and gun materials as a separate Doom mod](backlog/ammo-and-materials-mod.md): take the ammo types and gun materials out of Doomerfall as a Doom mod that works without Daggerfall.
- [Artifacts that spawn friendly monsters](backlog/friendly-monster-artifacts.md): Sanguine Rose and Skull of Corruption; no friendly monster system exists. Not soon (owner, 2026-12-04).
- [Greater NPC bot variety](backlog/greater-npc-bot-variety.md): Add bot types for guards and classes.
- [Magic: effects on enemies](backlog/magic-effects-on-enemies.md): Pacify and Charm, Paralyze, Soul Trap, Ranged Attack Suppression, Detect; not an initial release target (owner, 2026-12-04).
- [Consider moving the project's tracking files to Markplane](backlog/markplane-port.md): A free tool for tracking work in markdown files; needs our files converted.
- [Revisit damage and resistances](backlog/revisit-damage-and-resistances.md): Rework how DRLA, Schism and DF damage rules combine; map damage types (Schism freeze, lightning) to DF elements; generic freezing.
- [Should open doors block monster sight?](backlog/should-open-doors-block-monster-sight.md): Decide whether to match DF's door sight rule.
- [Status effects on mooks](backlog/status-effects-on-mooks.md): Extend DF status effects to Doom mooks.
- [Support texture packs and lighting mods](backlog/support-texture-packs-and-lighting-mods.md): Carry DF visual mods into the converter.
- [Texture packs: Daggerfall unpacks PNGs for Doom](backlog/texture-pack-sharing.md): Daggerfall unpacks .dfmod textures to PNGs Doom reads (owner, 2026-11-27).

## Late development polish

- [Every door leaves the dungeon or building](backlog/every-door-exits.md): medium priority; Sonnet investigates and fixes, Opus reviews the code (owner, 2026-11-28). (**medium**)
- [Bug: sleeping enemies](backlog/sleeping-enemies-bug.md): medium priority; save backed up (owner, 2026-11-28). (**medium**)
- [Test tools that are broken, stale or unreliable](backlog/test-tools-broken-or-stale.md): old test tools that fail, point at missing builds or give random results. (**medium**)
- [Aeons of Death support](backlog/aeons-of-death-support.md): add Aeons of Death support; scope (weapons, monsters or both) open. (owner, 2026-12-04)
- [Spent casings from DRLA guns (using Schism's casings)](backlog/drla-gun-casings.md): later; eject Schism's brass and shells from DRLA ballistic guns, capped on the floor.
- [Exact collision: effects on the player and monsters](backlog/exact-collision-gameplay-effects.md): slopes and limits once collision matches the models; separate from the converter. (owner, 2026-12-02)
- [Graceful save and load screen](backlog/graceful-save-and-load-screen.md): Stop showing "paused" during saves and loads.
- [Horseback riding in Doom](backlog/horseback-riding.md): riding a horse or cart changes Doom movement; effects, speeds and mounted combat open.
- [Powerup timers on the HUD](backlog/hud-powerup-timers.md): revisit showing powerup timers after the HUD rework
- [Spell Resistance and Absorption against monster attacks](backlog/magic-vs-monster-attacks.md): not for now; double-counting and magicka restore concerns.
- [Monsters placed on moving platforms get stuck](backlog/moving-platform-monsters.md): leaders and escorts placed on platforms that move after load; owner doesn't care for now.
- [Re-review how guns from other Doom mods are tiered](backlog/non-drla-gun-tiers.md): shops tier other mods' guns by WeaponValues.txt's inferred tiers for now; re-review whether a real DPS tier is wanted.
- [Remove all sources of Doom armor](backlog/remove-doom-armor.md): Doom armor is non-functional; remove pickups, drops, stock and kit.
- [Rename three materials: Moonstone, Dwemer, Orichalcum](backlog/rename-materials.md): card filled out, ready for todo if the owner decides to do it.
- [Triage agent reports so questions and oversights are not missed](backlog/report-triage.md): agent-report questions and oversights are not being triaged (93 files, 318 items); triage them and make it routine.
- [Review native Doom monster drops](backlog/review-native-doom-monster-drops.md): Doom monsters keep native drops for now. Decide later whether to keep them.
- [Schism and Walpurgis monsters in the encounter armies](backlog/schism-walpurgis-monsters.md): later; armies keep today's monsters for now.
- [Soul Bound forces powers that do nothing on guns](backlog/soulbound-forced-gun-powers.md): some souls force a power that does nothing on a gun; leave, drop it, or don't offer those souls.
- [Spell Breaker becomes a ring](backlog/spellbreaker-ring.md): the quest artifact shield turns into a ring while shields are out.
- [Support all Walpurgis and Schism weapons](backlog/walpurgis-schism-weapons.md): every weapon from both mods, later; Schism wins where graphics are shared.
- [Weapon cook-off](backlog/weapon-cook-off.md): magazine-fed guns fire off their magazine at about 200 heat; needs the heat model; threshold and behaviour open.
- [Weapon heat and heat shimmer](backlog/weapon-heat-shimmer.md): test build with presets made (2026-12-09); waiting on the owner's picks (cap, cooling, max heat), then metal-mask heat sources.
- [Rising weapon smoke plume (screen effect)](backlog/weapon-smoke-plume.md): later; screen-space smoke from each barrel that trails when barrels spin or the player turns/moves.
- [Lingering world gun smoke (world sprites)](backlog/world-gun-smoke.md): fairly high (smoke work), after the weapon plume; faint puffs left in the world that build up with sustained fire.
- [Convert Daggerfall Save (low priority)](backlog/convert-daggerfall-save.md): Menu entry that loads a plain Daggerfall save, with a pistol and ammo. Low priority. (**low**)
- [Daggerfall Unity places wilderness trees where Doom does](backlog/wilderness-trees-same-seed.md): very low priority; give our Daggerfall Unity the same random seed for wilderness objects as Doom, so the two can be compared by eye. (**low**)
- [Skills for the Duke 2 Rifle and the Mother-in-Law](backlog/duke2-mother-in-law-skills.md): card complete; extremely low priority. (**extremely low**)

## Left over from finished cards

- [Fix the converter causes of dungeon invisible walls in open air](backlog/dungeon-open-air-converter-causes.md): 377 of 873 dungeon invisible walls are map differences with four converter causes (46 more map differences, headroom under the box, have no cause yet): A, a face voting over two layouts (177); B, the sliver pass ...
- [Overnight supervisor does not start planning lanes](backlog/overnight-supervisor-planning-lanes.md): Planning items in `work/planning/<lane>/` run when a lane is started with `queue.ps1`, but the unattended supervisor `scripts/overnight/overnight.ps1` only starts lanes from `work\queue`, so it never picks them up. The ...
- [ProjectileTag.zs would be defined twice by two mods](backlog/projectiletag-file-loaded-twice.md): Two mods that both include `mods/doomerfall/src/zscript/ProjectileTag.zs` in one load order would define its classes twice, a ZScript error. When the ammo and materials mod (`work/backlog/ammo-and-materials-mod.md`) is ...
- [Test bot - more main quest dungeons finished by Haiku](backlog/questbot-finish-more-main-quest-dungeons.md): Haiku has finished only 2 of the 19 main quest dungeon stages, so the weekly replay covers only those. Waiting on the two suspected bugs `20261214-doom-crash-loading-mainquest-dungeon-saves.md` (9 stages) and ...
- [Test bot - town gate start, people by name, locked doors](backlog/questbot-town-gate-names-and-locked-doors.md): The bot reaches a town person only from a setup start at a building door, because the town has no gate list. It cannot pick a person by their Daggerfall name, since its actor list has no names. Locked dungeon doors ...
- [Rail guns are not reached by the ammo shot hook](backlog/rail-guns-no-ammo-shot-hook.md): Loaded ammo can change the pellets, damage and spread of bullet shots, but guns that fire with `A_RailAttack` (Gauss Rifle, Anti-Materiel Rifle, Soulstorm Rifle, Mysterious Magnum) have no hook, so an ammo effect cannot ...
- [Walk-through palace walls and one town house](backlog/walk-through-palaces-and-town-house.md): The collision report found but did not fix these: Castle Daggerfall's and Castle Wayrest's palace walls have no blocking line at ground level, Castle Daggerfall's east and south wall walks have no top, and one L-shaped ...
- [Test tool changes that were never merged](backlog/unmerged-test-tool-changes.md): Commits c215825d and c8f44edf on `overnight/harness` add a `-dftesthp` Daggerfall test hook, `tools/common/unminimized.py` and changes to 9 test scripts. They are from early December and need rechecking before a merge. ... (**low**)

## Other

- [Extraction Playtest: take out the autosaves and DEV: FORCE SAVE](backlog/extraction-remove-test-saves.md): remove the temporary autosaves and the DEV: FORCE SAVE option from Extraction Playtest, leaving only Save and Exit.
- [Gun drawing box format](backlog/gun-drawing-box-format.md): store the flash layers and textures cut to the gun's box instead of whole 640x480 canvases.
- [Loud ammo plays louder than normal](backlog/loud-ammo-over-100-volume.md): some ammos play louder than a gun's normal volume. Holds the owner's numbers.
- [Release the monster viewer as a public tool](backlog/monster-viewer-public-tool.md): a clean, separate download that reads monster data straight from PK3 files or folders.
- [FlowCards: message a lane's agent when a card is sent to it](backlog/flowcards-lane-hook.md): Waits on: the owner choosing to want it ("optionally"). Not built by the FlowCards setup run (`work/notes/20261214-215642.md`). (**low**)
