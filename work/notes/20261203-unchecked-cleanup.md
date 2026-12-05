# 2026-12-03: questions-unchecked.md cleanup and Q&A sheet retirement

Owner request 2026-12-03: filter `work/questions-unchecked.md` (167 items), move settled items to decisions, build a
short indexed `work/questions.md` with files in `work/questions/`, and retire the numbered Q&A sheet. Items are numbered
U1-U167 in the order they stood in the file (a copy of the old file was not committed; see git history for
`work/questions-unchecked.md` before this change). "D:" = `gamedesign/decisions/`.

## Resolved (81)

- U1-U5: already marked resolved; D:20261127-unchecked-owner.md.
- U8: already resolved via Manager; backlog `non-drla-gun-tiers`.
- U15: already resolved via Manager (exceptions wait for shoplevels 06).
- U11 Energy burn from direct hits only: follows the owner's "Splash neither causes nor converts burn" (D:20261126-energy-weapons-owner.md).
- U18 Daggerfall time during Doom menus: follows (Daggerfall owns time, and Daggerfall Unity stops world time while a menu is open); engineering to verify.
- U19 town doors lock: D:20261127-starter-materials-doors-lockpicks-owner.md (doors stay as they are).
- U20 outdoor pickpocket guards: overtaken by outdoor guard bots, D:20261201-outdoor-guards-level-change.md.
- U25 old ammo overlay: HUD rework, D:20261128-hud-details-owner.md (coloured ammo icon; HUD per mockup).
- U30 outdoor water: D:20261127-qa-batch9-owner.md (as in Daggerfall).
- U31 swimming eye drop: same decision (outdoor water as in Daggerfall, so the full drop).
- U34 attribute bonuses multiply or add: D:20261127-attribute-rework-owner.md and 20261127-increased-vs-more-owner.md (add into one pool).
- U35 Luck crit scope: attribute rework (once per blast, every direct hit, not burn ticks); spawned blasts in Spawn state should roll (engineering fix).
- U37 Marksman Pistol fastest: Q&A 82 (Scout multiplier scale); now D:20261203-pistols-perks-sheet-owner.md.
- U38 pool unmultiplied: Q&A 83, same file.
- U39 30-degree V in total: Q&A 84, same file.
- U41 DDLOC lines in the console: AGENTS.md working rule (diagnostics never reach the player's console); hide unless dd_debugmessages.
- U48 freeze language mapping: D:20261128-seed-stability-owner.md and 20261202-no-old-save-compat-owner.md (may change between versions pre-release).
- U49 town overhang tops: D:20261128-collision-shotgun-owner.md (solid 3D floors).
- U51 fullbright door models in towns: follows "converted maps must look very close to Daggerfall" (take the walls' light).
- U52 shotgun push added or total: D:20261128-collision-shotgun-owner.md (extra push, 10/20 ft).
- U53 Shotguns 100 reload: D:20261202-shotguns-25-spread-owner.md (100 gives only 35%).
- U54 fast shotgun stagger: D:20261201-shotguns-repguards-owner.md (fine for now).
- U55 weaker stock pellet push: moot; stock push unchanged (D:20261128-collision-shotgun-owner.md).
- U56 governing attribute learning multiplier: D:20261127-townspeople-owner.md ("whatever Daggerfall applied"; Daggerfall Unity applies none).
- U58 energy cone per side: D:20261201-energy-splash-full-cone-owner.md.
- U59 splash merge across tics: D:20261201-monster-prices-multihit-splash-owner.md ("multi hits can all splash").
- U60 fall damage curve: D:20261127-qa-batch1-owner.md, confirmed in qa-batch11.
- U62 lockpick sources and rates: D:20261127-starter-materials-doors-lockpicks-owner.md (sources named; rates are constrained judgment).
- U65 starting town quest gold: D:20261127-levitate-hitbox-questgold-owner.md plus "the world does not scale to the player" (town level stands).
- U66 Demons at doorways: D:20261127-levitate-hitbox-questgold-owner.md (full hitboxes) and the 2026-11-24 acceptance; backlog `monsters-at-doors`.
- U67 dungeon 8-unit grid: D:20261128-collision-shotgun-owner.md (grid stays 12).
- U71 guard Luck roll repeats: follows fixed seeds (each guard called is its own fact; a saved per-building count, reload repeats); engineering.
- U72 long saves: D:20261128-collision-shotgun-owner.md (keep waiting; fix the net-command crash).
- U73 interior doors: D:20261127-qa-batch9-owner.md (groom), Daggerfall never starts them locked, hinged doors keep their position (World Persistence row).
- U76 grid default 12/8/quad: D:20261128-collision-shotgun-owner.md.
- U77 save the guard count: same as U71.
- U79 passive guard crime: D:20261128-guards-daggerfall-rules-owner.md (exactly as Daggerfall Unity).
- U83 reputation guards: D:20261201-shotguns-repguards-owner.md (Doom guard bots under Daggerfall's rules).
- U85 monsters vs passive guards: D:20261128-guards-daggerfall-rules-owner.md (monster fights exactly as Daggerfall: they leave holding guards alone).
- U87 ambush pack stays until its leader dies: object permanence principle (gamedesign.md).
- U89 gizmo loot rate: D:20261201-drlax-dungeon-loot-owner.md (2026-12-02 line: parity rate).
- U91 passive guard reputation: guards rules plus D:20261201-outdoor-guards-level-change.md (Daggerfall's flow; the surrender trigger is a build gap).
- U93 pop graphic choice: Q&A 9, D:20261127-automatics-tuning-owner.md (Schism pop graphic).
- U95 followers after leader dies persist: object permanence; backlog `quests-full-version`.
- U96 palace danger: D:20261127-interior-danger-from-quality-owner.md.
- U104 door bashing: gamedesign.md Interactive World row (door bashing follows Daggerfall's checks) and guards rules.
- U105 town guards targeting each other: guards rules (one team, as Daggerfall); a bug.
- U106 Orsinium orcs vs Doom monsters: as U85 (passive guards and monsters leave each other alone until provoked).
- U107 fatigue on the HUD: D:20261128-hud-details-owner.md (stamina bar).
- U108 Daggerfall HUD behind popups: HUD decisions (the Doomerfall HUD is the HUD); a bug.
- U114 quest item on outdoor Imp: D:20261201-quest-standins-entry-outdoor-int-owner.md item 1.
- U115 Onyx Modpack: "Daggerfall's systems are all planned" (armor comes later); leave it.
- U118 loot parity counting: D:20261201-drlax-dungeon-loot-owner.md (compared locally, agent chooses).
- U119 loot kinds: same (health and ammo stay; permanent loot at 66%).
- U120 powerup and gizmo rates: same (parity).
- U121 bought points wait for rest: follows the merged "levels wait for rest" rule.
- U123 guard bots kill civilians: D:20261201-doom-weapons-identified-guards-civilians-owner.md.
- U124 calm and teleport messages: D:20261201-quest-standins-entry-outdoor-int-owner.md item 5.
- U125 monster DPS blend: D:20261201-monster-prices-multihit-splash-owner.md (10% floor).
- U126 summoner test corpses: D:20261202-fontpack-tests-prices-owner.md ("No").
- U129 enchantment pool on drop and retake: World logic (a retaken gun keeps its pool); a bug.
- U130 enchantment damage gives Skill XP: Skill XP counts all damage dealt (gamedesign.md Progression row).
- U131 quest foes in entry zones: D:20261201-quest-standins-entry-outdoor-int-owner.md item 2.
- U132 tiny dungeon entry cap: same item (product owner's lean stands).
- U133 outdoor pack forget distance: same, item 3.
- U134 enchanted gun names: D:20261201-items-drop-identified-owner.md (Daggerfall's names).
- U135 floor glow: same (glow if easy).
- U136 drop identified: same, narrowed by D:20261201-doom-weapons-identified-guards-civilians-owner.md.
- U141 shop legendary two thirds: D:20261201-drlax-dungeon-loot-owner.md ("up to twice as rare").
- U142 outdoor ambush item to inventory: D:20261201-quest-standins-entry-outdoor-int-owner.md item 1.
- U143 scaled enchantment display: same, item 4.
- U148 all magic loot identified: D:20261201-doom-weapons-identified-guards-civilians-owner.md (only Doom weapons).
- U149 cap on the projectile floor: D:20261201-monster-prices-multihit-splash-owner.md (keep the floor as is).
- U151 test HP hook: D:20261202-fontpack-tests-prices-owner.md (perk tests run with god mode or high HP).
- U157 random packs kept forever: D:20261202-off-window-monsters-owner.md (untouched from seed, touched frozen, damage may wear off).
- U158 quest leaders wander: Stealth row (monsters idle until the detection bar fills or the player fires).
- U166 calmed foe immunity: owner's words in card `questsfull` 03; new D:20261202-calmed-foes-owner.md (only the punch kills).
- Totals: 81 resolved + 57 dropped + 0 unanswerable + 29 still open = 167.


## Not a real question (dropped) (57)

- U6 worn goods price after repair, U7 lot overflow on shelves, U9 exception share, U16 Doom gun tier weights, U21 tier-first rolls, U33 exception week timing: constrained tuning within the owner's shop design; owner: "good enough, we can revisit later" (D:20261127-unchecked-owner.md). Play-test.
- U13 skill point sound, U14 message on a bought point, U17 Tab menu labels, U26 notice on gun swap, U32 Luck crit cue, U70 Skill XP feedback, U94 pop on walls, U144 fist icon in the hotkey menu, U165 frozen calm pose: cosmetic or polish; play-test notes, not design forks.
- U22 Personality 0 test, U28-U29 New Game driver, U36 find-NPC run budget, U78 war rooms harness, U97 door-walk harness, U112 CrashReport commit, U117 branch acceptance, U145 done-check stand-in, U150 Unity editor, U159 install.py DLLs, U160 quest proof method: harness, merge or test notes.
- U23 running while standing: card wording (held and moving) stands; U24 horse or cart stops Running: Daggerfall rule; riding is backlog `horseback-riding`.
- U27 backstab awareness: interim until the detection bar (Stealth row) defines awareness.
- U40 StormUzi, SussGun, Nuclear Onslaught bands: measure their real fire rate under the owner's tics rule (engineering follow-up, no design fork).
- U42 quest items at markers: overtaken by `questsfull` 01 (people and items).
- U43 other mods' pistols mid-scale: engineering default.
- U44 exterior phantom walls, U45-U47 collision metric set, Crux and ceiling pass, U81 default-route change, U98-U102 shared map generator (proposal, budget, interior smoothing, rollout, raster fix): engineering or overtaken by the exact-shape converter (`dungeonshape` 02-04, owner 2026-12-03) and "load times first" (D:20261128-collision-shotgun-owner.md).
- U64 follow-up quest reward level: belongs to backlog `quest-reward-scaling`.
- U80 passive guard weapons: backlog `guard-variety`.
- U82 outdoor encounters card, U88 outdoor `create foe`, U116 lost outdoor quest Imp: overtaken by `outdoorpacks`.
- U84 provoked guards seek the player: backlog `guard-behavior-and-pathfinding` (owner: do not raise).
- U86 town theme for quest foes: overtaken by fixed quest leaders (D:20261128-hud-quest-leaders-owner.md) and `questsfull` 05.
- U92 mod pack fitting: overtaken by the merged `modpackuse` card (mod pack applies at once).
- U113 save while desynced: engineering under milestone hurdle 3 (block the save), not a design fork.
- U122 hotkey row mockup: overtaken; the row is built.
- U147 reach-exterior-piles to todo: scheduling; the product owner can propose it in backlog review.
- U152 exact partition to todo: overtaken (`dungeonshape` 02-03 built).
- U153 monsters on 45-70 degree slopes: belongs to backlog `exact-collision-gameplay-effects`.
- U154 Hauling details: follow the increased-pool rule; the rest is engineering.

## Unanswerable as asked (0)

None; vague items were either settled, dropped as polish, or rewritten into the open files below.

## Still open (29 items, merged into 19 questions in `work/questions.md`)

- U163, U167 doors 15 and 4: `questions/20261203-exact-shape-doors.md`.
- U164 calmed foes solid: `questions/20261203-calmed-foes-solid.md`.
- U155 Doomguy class: `questions/20261203-doomguy-class.md`.
- U161 self spells: `questions/20261203-self-spell-cast-on-choose.md`.
- U57, U63 Inpulsa generations: `questions/20261203-inpulsa-chain-generations.md`.
- U12, U137, U138, U139 damage stacking: `questions/20261203-damage-stacking-leftovers.md`.
- U10, U109, U110, U111 perk details: `questions/20261203-perk-detail-leftovers.md`.
- U61 Jumping 75: `questions/20261203-jumping-75-perk.md`.
- U74 unclear DRLA gun skills: `questions/20261203-unclear-drla-gun-skills.md`.
- U68, U69, U75 townspeople walking: `questions/20261203-townspeople-walking-proposal.md`.
- U50 outdoor night torch: `questions/20261203-outdoor-night-torch.md`.
- U127 enchanted gun repairs: `questions/20261203-enchanted-gun-repairs.md`.
- U128 inert gun enchantments: `questions/20261203-inert-gun-enchantments.md`.
- U90 gizmo familiar prizes: `questions/20261203-gizmo-familiar-prizes.md`.
- U140 supply crates: `questions/20261203-supply-crates.md`.
- U103 Find NPC scope: `questions/20261203-find-npc-scope.md`.
- U146 quest item copies indoors: `questions/20261203-quest-item-copies-indoors.md`.
- U156 quest packs after travel: `questions/20261203-quest-packs-after-travel.md`.
- U162 nobody home at night: `questions/20261203-nobody-home-at-night.md`.

## Q&A sheet `work/notes/20261127-owner-qa.md` retired

Open items found: 67, 69, 81 were not marked answered, but D:20261202-fontpack-tests-prices-owner.md settles them (67,
69: tests reject blank screenshots, perk tests protected; 81: font part later overruled to a future idea). So no sheet
item was still open. Coverage of answered items:

- 1: 20261127-menus-gunskills-owner. 2, 5-8: qa-batch1. 3, 4: qa-batch11. 9: automatics-tuning, qa-batch11. 10-14: qa-batch2.
  15-18, 20: qa-batch3. 19, 21, 79, 80: menus-gunskills. 22, 25-30: qa-batch4. 23: starter-materials-doors-lockpicks.
  31, 33-36: qa-batch5 (cells: the second qa-batch5 line). 32, 77, 78, 86: qa-batch12. 37, 38, 43, 44, 39, 40: qa-batch6.
  41, 42: moved to backlog `horseback-riding`. 45-48, 50: qa-batch7. 51, 53-57: qa-batch8. 58-62: qa-batch9.
  63-66, 68, 70: qa-batch10. 67, 69, 81: fontpack-tests-prices. 72-76: daedric-at-best-smith, town-buildings-own-quality,
  leather-chain-below-iron, interior-danger-from-quality, shop-stock-numbers-owner. 85: energy-splash-spread. 88:
  townspeople. (49 does not exist on the sheet.)
- Missing, added 2026-12-03 (detail file plus appended index line): 24 gizmos (20261203-gizmos-seeded-sheet-owner),
  52 poison (20261203-poison-through-daggerfall-sheet-owner), 71 jump height (20261203-jump-height-on-load-sheet-owner),
  82-84 pistols (20261203-pistols-perks-sheet-owner), 87 custom-class reroute (20261203-custom-class-reroute-sheet-owner).
- 89: still in `work/questions-on-hold.md` (left unchanged as asked). Note: D:20261202-off-window-monsters-owner.md says it
  settles 89 for monsters; only the projectiles part remains.

## Decisions added

- D:20261202-calmed-foes-owner.md (owner's words from card `questsfull` 03).
- The five sheet files above. Six index lines appended to `gamedesign/decisions.md` with `>>`.
