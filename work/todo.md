# Todo

Work that is ready to do automatically, sorted highest to lowest priority (owner, 2026-12-02: always keep it sorted).
Every item is approved by the owner, needs no owner input, and depends only on finished work or earlier items. Anything
else stays in `work/backlog.md`. Merged work is recorded in `CHANGELOG.md`, not here. Items waiting on owner input go
to `work/refinement/` with a "Sent back" note.

## Rules

- Take the highest item that can start. Never take work from `work/backlog.md`.
- If an item turns out to need owner input, send it back to `work/refinement/` with a "Sent back" note and continue
  with the next item that does not depend on it.
- When an item is merged, remove it from this file.
- The manager merges verified work into `integration` without asking (owner, 2026-12-03). Do not merge to `main`, push, or make owner-level design
  choices.
- Stop if weekly plan usage reaches 95%, extra usage becomes enabled, two runs in a row fail to make verified progress,
  or the right next step is unclear.

## Status

- Play runs integration 38505dad (batch 39, copied 2026-12-06 06:33 with the owner's OK). Integration is 01777331; everything after 38505dad is test tools and docs only, so play is current.
- Keep 4 lanes going (owner, 2026-12-01).
- No high or critical card can start (2026-12-06): questsfull 02 was blocked on an owner question, answered 2026-12-06 (leaders in houses: smaller monsters, see the card); crowd spells through walls (high, owner: "Doom rules") is with the PO in `work/refinement/magic-06b-crowd-spell-followups.md`.
- Priority not set by the owner yet: `bugfix` b7 look reach +30% (`work/queue/bugfix/b7.sonnet.look-reach-30-percent.md`) and `materials` 01 world-placed guns get a material (`work/queue/materials/01.opus.weapon-material-tints.md`; tint part removed, runs after `materialtint` 02).
- Open owner questions from merged work: Doomguy borrows the Warrior's attributes, biography and broadsword; picking a self spell casts it at once.

## Ready, highest priority first
00. `levelup` 02 (`work/queue/levelup/02.opus.clean-loads.md`), approved by the owner, 2026-12-10, **critical priority**: loads must not carry past game state (known: unspent level-up via the close key, windows left open by Doom's load).
00b. `levelup` 03 (`work/queue/levelup/03.opus.load-and-death-audit.md`), approved by the owner, 2026-12-10, **critical priority**, after levelup 02: audit clean loads and death sync, fix what it finds, report what it passes on.
00b2. `droppiles` 01 (`work/queue/droppiles/01.opus.drop-piles-persist.md`), approved by the owner, 2026-12-10, **critical priority**: monster-drop piles vanish across visits and loads.
00b3. `oversightfix` 01 (`work/queue/oversightfix/01.opus.shop-guns-after-load.md`), approved by the owner, 2026-12-10, **critical priority**: shops sell no guns after a fresh-session load.
00b4. `oversightfix` 02 (`work/queue/oversightfix/02.opus.building-doors-lock.md`), approved by the owner, 2026-12-10, **critical priority**: Doom doesn't lock building doors (owner confirmed).
00b5. `oversightfix` 06 (`work/queue/oversightfix/06.sonnet.overnight-commits-only-work.md`), approved by the owner, 2026-12-10, **critical priority**: overnight lane saves commit only their work, never logs with machine or license details.
00c. `cleanup` 01 (`work/queue/cleanup/01.sonnet.remove-old-random-pack-code.md`), approved by the owner, 2026-12-10, **high priority**: delete the old random outdoor pack code the redo left behind.
00d. `oversightfix` 03 (`work/queue/oversightfix/03.opus.quest-targets-ignore-monsters.md`), approved by the owner, 2026-12-10, **high priority**: quest targets don't fight or take damage from other monsters.
0b. `magic` 08 (`work/queue/magic/08.opus.touch-spells-centre.md`), approved by the owner, 2026-12-09, **high priority**: touch spells land on the touched monster or at Doom punch reach in front of the player, through one common point.
0c. `magic` 09 (`work/queue/magic/09.opus.crowd-spells-line-of-sight.md`), approved by the owner, 2026-12-09, **high priority, after `magic` 08**: crowd spells affect the nearest X monsters Doom's splash would reach (sight and distance), so walls block them.
0d. `testsaves` 01 (`work/queue/testsaves/01.opus.gun-test.md`), approved by the owner, 2026-12-09, **high priority**: generator plus gun test setup, every supported gun in every material with lots of ammo in every ammo material, split as the engine allows.
0e. `testsaves` 02 (`work/queue/testsaves/02.opus.magic.md`), approved by the owner, 2026-12-09, **high priority, after `testsaves` 01**: magic test save, every spell gathered by script, full spellmaker access, lots of gold, maxed magic skills, awake monsters.
0f. `heat` 02 (`work/queue/heat/02.opus.per-gun-heat-test-batch.md`, **high**, owner asked 2026-12-10): per-gun heat values, thermal pulse and BFG burst from `work/refinement/heat-02-per-gun-heat-values.md`, as a play-test batch in `review/heat-02`.
0g. `weaponloot` 01 (`work/queue/weaponloot/01.opus.doom-weapons-replace-all.md`), approved by the owner, 2026-12-09, **high priority**: every Daggerfall weapon becomes a playable Doom weapon (or Doom item) at its rarity, keeping its material, through the existing loot systems.
0h. `storeammo` 02 (`work/queue/storeammo/02.opus.shop-ammo-lots.md`), approved by the owner, 2026-12-10, **high priority**: much more shop ammo through shop lots; specialty stocks, general stores about 200 of basic types, quality shapes amount and rarity.
0i. `ammoprices` 02 (`work/queue/ammoprices/02.sonnet.triple-ammo-prices.md`), approved by the owner, 2026-12-10, **high priority**: triple every ammo price from where it is now, all tiers; reprice on load.
0j. `townspeople` 04 (`work/queue/townspeople/04.opus.hangouts-by-size.md`), approved by the owner, 2026-12-10, **high priority**: haunts include houses weighted by size; natural standing groups; agent has creative liberty and reports back.
0k. `civilwar` 01 (`work/queue/civilwar/01.opus.normal-enemies.md`), approved by the owner, 2026-12-10, **high priority**: Civil War armies are normal enemies that also fight each other; stances removed.

##Medium 
3. `seeds` 01 (`work/queue/seeds/01.opus.quest-foes-and-quest-rolls.md`), approved by the owner, 2026-12-04, **medium priority**: deterministic quest foe names and quest rolls.
15j. `bugfix` b9 (`work/queue/bugfix/b9.opus.drla-assembly-keeps-material.md`), approved by the owner, 2026-12-06, **medium priority**: DRLA assemblies keep the source weapon's material.
18. `mainquest` 02 (`work/queue/mainquest/02.opus.main-quest-pass.md`), owner 2026-12-02, medium-low priority: play every
   main quest stage and list blockers, with fast scripted runs that become a weekly health test (owner, 2026-12-04). **Runs only after the known quest issues are fixed (`questsfull`) and magic works (`magic` cards for Mark and Recall and
   3x HP restoration; damage spells not needed)** (owner, 2026-12-04: otherwise too many reports to triage).

19. `skillperks` 12 (`work/queue/skillperks/12.sonnet.jumping-75-no-fall-damage.md`), owner 2026-12-03: Jumping 75 negates fall damage.
20. `skillperks` 13 (`work/queue/skillperks/13.opus.energy-weapons-explosions.md`), approved by the owner, 2026-12-04:
    Energy Weapons burn conversion and explosions at 50, 75 and 100.
21. `townspeople` 02 (`work/queue/townspeople/02.opus.walk-through-real-doors.md`), owner 2026-12-03: townspeople walk through real doors; check schedules.

15k. `supplycrates` 01 (`work/queue/supplycrates/01.opus.remove-supply-crate-piles.md`), approved by the owner, 2026-12-09, **medium priority**: remove supply crate piles (1 to 3 items stacked on one spot) from dungeons.
15l. `launcher` 01 (`work/queue/launcher/01.sonnet.fullscreen-as-uzdoom.md`), approved by the owner, 2026-12-10, **medium priority**: player install starts fullscreen or windowed as UZDoom saved it.
15m. `oversightfix` 04 (`work/queue/oversightfix/04.opus.outdoor-npc-use.md`), approved by the owner, 2026-12-10, **medium priority**: Use works on outdoor faction NPCs (covens).
15n. `netevents` 01 (`work/queue/netevents/01.opus.no-bridge-data-through-netcode.md`), approved by the owner, 2026-12-10, **medium priority**: find why bridge data goes through Doom's netcode; move it to the bridge and forbid it unless there's a real reason.
15o. `oversightfix` 05 (`work/queue/oversightfix/05.opus.fast-travel-position-handshake.md`), approved by the owner, 2026-12-10, **medium priority**: fast travel can't pull the player back.

## Medium-low

21a. `lockpick` 06 (`work/queue/lockpick/06.opus.several-targets.md`), approved by the owner, 2026-12-09, **medium-low priority**: lockpicking minigame with 1 to 5 arcs by lock difficulty, Use or Fire to pick, retries by skill, input held until done, Escape quits.
21a2. `lockpick` 07 (`work/queue/lockpick/07.opus.minigame-sounds.md`), approved by the owner, 2026-12-09, **medium-low priority, after `lockpick` 06**: propose candidate sounds for the four lockpicking moments (hit, win, miss, pick breaks) for the owner to choose.
21a3. `mainquestlevels` 04 (`work/queue/mainquestlevels/04.opus.main-quest-dungeon-themes.md`), approved by the owner, 2026-12-09, **medium-low priority**: proposal of main quest dungeon enemy themes, with what Daggerfall had there.

## Low

21b0. `graveyards` 01 (`work/queue/graveyards/01.opus.skip-random-quests.md`), approved by the owner, 2026-12-09, **low priority**: quests that pick a random dungeon skip the 28 graveyards with no entrance.
21b01. `mainquestlevels` 05 (`work/queue/mainquestlevels/05.opus.relevel-story-revisits-research.md`), approved by the owner, 2026-12-09, **low priority**: research which main quest revisits have a story reason and new Daggerfall enemies; report back, no game change.
21b02. `reflex` 01 (`work/queue/reflex/01.sonnet.remove-reflex-list.md`), approved by the owner, 2026-12-10, **low priority**: remove the reflex list from the New Game summary sheet.

21b. `bugfix` c1 (`work/queue/bugfix/c1.sonnet.look-registry-dangling-pointer.md`), approved by the owner, 2026-12-06, **low priority**: look registry keeps no dangling actor pointer.

22. `testtools` 01 (`work/queue/testtools/01.sonnet.test-games-outlive-timeout.md`), approved by the owner, 2026-12-04, **low priority**: test games must not outlive their quiet_run timeout.

23. `bugfix` 15 (`work/queue/bugfix/15.sonnet.teleport-failed-message.md`), approved by the owner, 2026-12-04, **low priority**: "Teleport failed" bug-report message.
24. `magic` 05 (`work/queue/magic/05.opus.soul-trap.md`), approved by the owner, 2026-12-04, **low priority**: Soul Trap gives the killed Doom monster's soul.
25. `magic` 04 (`work/queue/magic/04.opus.damage-spells-proposal.md`), approved by the owner, 2026-12-04, **lower priority**: proposal for damage spells on Schism spell weapons (proposal only).
25a. `magic` 07 (`work/queue/magic/07.sonnet.fractional-magicka-saved.md`), approved by the owner, 2026-12-09, **low priority**: leftover fractional magicka is saved.
26. `seeds` 02 (`work/queue/seeds/held/02.opus.loot-outside-lootseed.md`), approved by the owner, 2026-12-04, **low priority**: loot rolled outside a LootSeed scope.
27. `seeds` 04 (`work/queue/seeds/held/04.opus.remaining-random-audit.md`), approved by the owner, 2026-12-04, **low priority**: finish the seed audit.
28. `seeds` 03 (`work/queue/seeds/held/03.sonnet.guard-and-creature-ids.md`), approved by the owner, 2026-12-04, **very low priority**: guard and creature ids from the clock.

29. `bugfix` 09b (`work/queue/bugfix/held/09b.opus.autosave-ammo-tier-investigation.md`), approved by the owner, 2026-12-04, **low priority**: investigate why map-change autosaves may skip ammo tiers and report to the owner (no fix).
30c. `bugfix` 29 (`work/queue/bugfix/held/29.sonnet.loot-polls-scan-whole-dungeon.md`), approved by the owner, 2026-12-05, **low priority**: two loot polls stop scanning the whole dungeon four times a second (after bugfix 22).
30d. `bugfix` 28 (`work/queue/bugfix/held/28.sonnet.drop-duplicate-shop-shelves.md`), approved by the owner, 2026-12-05, **low priority**: Daggerfall's save stops keeping a second copy of shop shelves that the pile ledger holds. Making sure it won't break the game is part of the task; a report with no change is acceptable. **Paused (owner, 2026-12-06)**: a run was stopped after 3 minutes; partial work on branch `held/bugfix-28-shop-shelves-partial`.

## Very low

30. `corpses` 01 (`work/queue/corpses/01.sonnet.all-corpses-decay.md`), approved by the owner, 2026-12-10, **very low priority**: every corpse decays; never-decay list removed.
31. `bfg` 01 (`work/queue/bfg/01.sonnet.bfg-uncommon.md`), approved by the owner, 2026-12-10, **very low priority**: BFG 9000 uncommon everywhere; no quest reward always a BFG.
32. `facing` 01 (`work/queue/facing/01.opus.monster-facing-doorway.md`), approved by the owner, 2026-12-10, **very low priority**: placed monsters face the nearest doorway, random fallback.

## Held until a condition is met (may start without asking once it is)

- (moved to lane `mapshape`, now running) `dungeonshape` 05 (`work/queue/mapshape/01.opus.exact-shape-all-map-types.md`), owner 2026-12-03: exact-shape
  collision for towns (roofs first), dungeon exteriors and wilderness slopes, consolidated into one converter core.
  Held until `dungeonshape` 04 (no invisible walls) is verified.
- `mainquest` 02 card sits in `work/queue/mainquest/held/` so the lane does not take it after 01.

25. `townoverhangs` 01 (`work/queue/townoverhangs/held/01.opus.town-overhang-3d-floors.md`): solid tops for town
   overhangs. Held until the owner reads the `mapgen` 01 proposal, which may solve it another way. May also be
   overtaken by `dungeonshape` 02.
