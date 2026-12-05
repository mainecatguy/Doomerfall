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

- Play runs integration 8bcf5355 (batch 24). Integration is 1ad5d00c (batch 35, 2026-12-04: quest travel and teleports, calmed foes, Doomguy endurance; batch 34 landed 2026-12-04 by the manager: townspeople walk through real doors; batch 33 before it: exact-shape exteriors behind DD_EXACT_SHAPE=1); copying it to play needs the owner's OK.
- Keep 4 lanes going (owner, 2026-12-01).
- Stopped by the owner 2026-12-04: the `bugfix` 05c run (branch `agent/bugfix-20261204-202150`, stop note in `work/notes/20261204-202150.md`). The card is trimmed to dungeon rest ambushes and held in `held/` until the outdoor packs redo is merged (owner: they could conflict); the bugfix lane is idle. Running: outdoor packs redo (lane-items, `work/queue/outdoorredo/01.opus.outdoor-packs-redo.md`; second run, continuing `agent/outdoorredo-20261204-213815` after the first stopped at its budget). Running: `bugfix` 12, 13, 14, 16 (lane-dungeon) and `magic` 02, 03 (main loop dir); low cards `bugfix` 15 and `magic` 04, 05 moved to `held/`. Merged 2026-12-04 as batch 35 (integration 1ad5d00c): `questsfull` 02b (travel and teleports) and 03 (calmed foes), and `skillcore` 11. Running: `questrewards` 02 (lane-quiet). Sent back to refinement: `playercollision` 01 (`work/refinement/playercollision-01.daggerfall-map-player-collision.md`). Stopped: `seeds` 01 (owner 2026-12-04: no tokens this week for medium and lower work; all seeds cards in `held/`). Exact exteriors and exact building interiors by default: `work/refinement/mapshape-wire-exteriors.md`.
- `outdoorpacks` 02 REJECTED by the owner 2026-12-03 (`agent/outdoorpacks-20261203-135151`, not merged): it stores packs as JSON records plus one record per death instead of the existing monster id and save codec system. Owner approved a redo 2026-12-04, **top priority**: `bugfix` 07 runs next in the bugfix lane (renamed `05a`), the redo was sent back to refinement and re-approved 2026-12-04 with the owner's new design (grid of wandering herds; item 1).
- `questsfull` paused: its branches are built on the rejected outdoor packs branch (state below). 04 and 05 are in `held/`.
- Open owner questions from merged work: Doomguy borrows the Warrior's attributes, biography and broadsword; picking a self spell casts it at once.
- `dungeonshape` 03 verified 2026-12-03 (`agent/dungeonshape-20261203-183658`), merged as batch 26 behind its off-by-default switch. Owner demo: `review\exact-shape-paired-20261203-3\play.bat`.

## Ready, highest priority first

1. outdoor packs redo, old `bugfix` 05b (`work/queue/outdoorredo/01.opus.outdoor-packs-redo.md`, running in lane-items since 2026-12-04), approved by the owner, 2026-12-04, **top priority**:
   outdoor packs redo with the owner's new design (grid of wandering herds, packs never expire, dead stay dead). Bugfix lane, from
   its last branch (`agent/bugfix-20261204-192912`).
2. `bugfix` 05c, HELD until the outdoor packs redo is merged (owner, 2026-12-04) (`work/queue/bugfix/held/05c.opus.encounter-trigger-and-spot-seeds.md`), approved by the owner, 2026-12-04, high priority: deterministic dungeon rest ambushes only (owner, 2026-12-04: outdoor part dropped, replaced by the outdoor redo); bugfix lane.
3. `seeds` 01 (`work/queue/seeds/01.opus.quest-foes-and-quest-rolls.md`), approved by the owner, 2026-12-04, **medium priority**: deterministic quest foe names and quest rolls.
4. `mapshape` 02 (`work/queue/mapshape/02.opus.wire-exact-exteriors.md`), approved by the owner, 2026-12-04: use
   exact-shape exteriors (towns, dungeon exteriors, wilderness) in the game, behind `DD_EXACT_SHAPE`.
5. `bugfix` 12 (`work/queue/bugfix/12.opus.paired-load-freeze.md`), approved by the owner, 2026-12-04, **high (critical bug) priority**: loading a save can leave paired games frozen.
6. `bugfix` 13 (`work/queue/bugfix/13.opus.load-in-building-quest-stall.md`), approved by the owner, 2026-12-04, **high priority**: loading a save inside a building stalls quests.
7. `bugfix` 14 (`work/queue/bugfix/14.opus.coven-doors.md`), approved by the owner, 2026-12-04, **high priority**: covens may have no dungeon door.
8. `bugfix` 16 (`work/queue/bugfix/16.opus.menu-background-disappears.md`), approved by the owner, 2026-12-04, **high priority**: the Doom game behind many Daggerfall menus disappears; make every menu show it.
9. `magic` 02 (`work/queue/magic/02.opus.mark-and-recall.md`), approved by the owner, 2026-12-04, **high priority**: Mark and Recall.
10. `magic` 03 (`work/queue/magic/03.sonnet.hp-restoration-3x.md`), approved by the owner, 2026-12-04, **high priority**: every HP restoration source is 3x.
11. `questrewards` 02 (`work/queue/questrewards/02.opus.doom-weapon-rewards.md`), approved by the owner, 2026-12-04, **high priority**: quest weapon rewards become Doom weapons.
12. `questsfull` 01 (`work/queue/questsfull/01.opus.people-and-items.md`), owner 2026-12-02, high priority, after
   `bugfix` 05b: people and items.
15. `questsfull` 05 (`work/queue/questsfull/05.opus.quest-leaders-and-packs.md`), owner 2026-12-02, high priority, after
   `bugfix` 05b: quest leaders and their packs.
16. `questsfull` 04 (`work/queue/questsfull/04.opus.never-exercised-commands.md`), owner 2026-12-02, high priority, after
   `bugfix` 05b: commands never exercised (after 1-3).

17. `corpsedecay` 01 (`work/queue/corpsedecay/01.opus.corpses-decay.md`), approved by the owner, 2026-12-04, **medium priority**: corpses decay after 3 game days; deaths are never forgotten.
18. `rifles` 02 (`work/queue/rifles/02.opus.common-rifles.md`), approved by the owner, 2026-12-04, **medium priority**: common rifles from Realm667 (Bolt-Action, Infantry, Lever-Action), uncommon Hunting Rifle, rare Schism Heavy Rifle; Light Carbine removed; credits.txt in every distribution.
19. `mainquest` 02 (`work/queue/mainquest/02.opus.main-quest-pass.md`), owner 2026-12-02, medium-low priority: play every
   main quest stage and list blockers, with fast scripted runs that become a weekly health test (owner, 2026-12-04). **Runs only after the known quest issues are fixed (`questsfull`) and magic works (`magic` cards for Mark and Recall and
   3x HP restoration; damage spells not needed)** (owner, 2026-12-04: otherwise too many reports to triage).

21. `skillperks` 12 (`work/queue/skillperks/12.sonnet.jumping-75-no-fall-damage.md`), owner 2026-12-03: Jumping 75 negates fall damage.
22. `skillperks` 13 (`work/queue/skillperks/13.opus.energy-weapons-explosions.md`), approved by the owner, 2026-12-04:
    Energy Weapons burn conversion and explosions at 50, 75 and 100.
23. `townspeople` 02 (`work/queue/townspeople/02.opus.walk-through-real-doors.md`), owner 2026-12-03: townspeople walk through real doors; check schedules.

24. `testtools` 01 (`work/queue/testtools/01.sonnet.test-games-outlive-timeout.md`), approved by the owner, 2026-12-04, **low priority**: test games must not outlive their quiet_run timeout.

25. `bugfix` 15 (`work/queue/bugfix/15.sonnet.teleport-failed-message.md`), approved by the owner, 2026-12-04, **low priority**: "Teleport failed" bug-report message.
26. `magic` 05 (`work/queue/magic/05.opus.soul-trap.md`), approved by the owner, 2026-12-04, **low priority**: Soul Trap gives the killed Doom monster's soul.
27. `magic` 04 (`work/queue/magic/04.opus.damage-spells-proposal.md`), approved by the owner, 2026-12-04, **lower priority**: proposal for damage spells on Schism spell weapons (proposal only).
28. `seeds` 02 (`work/queue/seeds/held/02.opus.loot-outside-lootseed.md`), approved by the owner, 2026-12-04, **low priority**: loot rolled outside a LootSeed scope.
29. `seeds` 04 (`work/queue/seeds/held/04.opus.remaining-random-audit.md`), approved by the owner, 2026-12-04, **low priority**: finish the seed audit.
30. `seeds` 03 (`work/queue/seeds/held/03.sonnet.guard-and-creature-ids.md`), approved by the owner, 2026-12-04, **very low priority**: guard and creature ids from the clock.

All seeds cards sit in `held/` (owner, 2026-12-04: "We need to work on more important things than seeds 1-4").

31. `bugfix` 09b (`work/queue/bugfix/held/09b.opus.autosave-ammo-tier-investigation.md`), approved by the owner, 2026-12-04, **low priority**: investigate why map-change autosaves may skip ammo tiers and report to the owner (no fix).
32. `testtools` 02 (`work/queue/testtools/02.sonnet.paired-tests-gpu-without-display.md`), approved by the owner, 2026-12-04, **low priority**: paired tests on the RTX 5080 with the display off.

## Held until a condition is met (may start without asking once it is)

- (moved to lane `mapshape`, now running) `dungeonshape` 05 (`work/queue/mapshape/01.opus.exact-shape-all-map-types.md`), owner 2026-12-03: exact-shape
  collision for towns (roofs first), dungeon exteriors and wilderness slopes, consolidated into one converter core.
  Held until `dungeonshape` 04 (no invisible walls) is verified.
- `mainquest` 02 card sits in `work/queue/mainquest/held/` so the lane does not take it after 01.

25. `townoverhangs` 01 (`work/queue/townoverhangs/held/01.opus.town-overhang-3d-floors.md`): solid tops for town
   overhangs. Held until the owner reads the `mapgen` 01 proposal, which may solve it another way. May also be
   overtaken by `dungeonshape` 02.

## Quests full, state 2026-12-03 (all on the rejected `outdoorpacks` 02 base)

- 01 people and items: unfinished, out of budget (`agent/questsfull-20261203-150901`); waits on an owner answer about forcing the social offer.
- 02 travel and teleports: verified (`agent/questsfull-20261203-163829`); cannot merge until it is moved off the rejected base.
- 03 calmed foes: unfinished (`agent/questsfull-20261203-181655`); three owner questions (pass-through when calm, frozen pose, immune to non-player damage).
- 05 quest leaders and packs: started on $3.20, untested (`agent/questsfull-20261203-185854`); held in `held/` until outdoor packs are redone, since it changes pack sending.

