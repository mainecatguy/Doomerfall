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

- Play runs integration f0e1ed9f (copied 2026-12-13 with the owner's OK). Newer merges are listed in `CHANGELOG.md`.
- Keep 4 lanes going (owner, 2026-12-01).
- No high or critical card can start (2026-12-06): questsfull 02 was blocked on an owner question, answered 2026-12-06 (leaders in houses: smaller monsters, see the card); crowd spells through walls (high, owner: "Doom rules") is with the PO in `work/refinement/magic-06b-crowd-spell-followups.md`.
- Open owner questions from merged work: Doomguy borrows the Warrior's attributes, biography and broadsword; picking a self spell casts it at once.

## Ready, highest priority first
0f. `heat` 02 (`work/queue/heat/02.opus.per-gun-heat-test-batch.md`, **high**, owner asked 2026-12-10): per-gun heat values, thermal pulse and BFG burst from `work/refinement/heat-02-per-gun-heat-values.md`, as a play-test batch in `review/heat-02`.
0g. `keybinds` 01 (`work/queue/keybinds/01.opus.default-keys.md`), approved by the owner, 2026-12-13, **high priority**: the owner's default key layout.
0h. `keybinds` 02 (`work/queue/keybinds/02.opus.kick-with-any-weapon.md`), approved by the owner, 2026-12-13, **high priority**: DRLA's kick pulled into our mod, usable with any weapon out while firing. After `keybinds` 01.
0i. `pausesync` 01 (`work/queue/pausesync/01.opus.pause-sync.md`), approved by the owner, 2026-12-13, **high priority**: pauses stay in sync between Doom and Daggerfall. Builds what is clearly needed; anything debatable, such as how damage is passed, is reported for the owner to review.
0j. `answerwindows` 01 (`work/queue/answerwindows/01.sonnet.forced-answer-windows.md`), approved by the owner, 2026-12-13, **high priority**: Doom's close key can't skip a Daggerfall question that must be answered.

##Medium 



## Medium-low


## Low





30d. `bugfix` 28 (`work/queue/bugfix/held/28.sonnet.drop-duplicate-shop-shelves.md`), approved by the owner, 2026-12-05, **low priority**: Daggerfall's save stops keeping a second copy of shop shelves that the pile ledger holds. Making sure it won't break the game is part of the task; a report with no change is acceptable. **Paused (owner, 2026-12-06)**: a run was stopped after 3 minutes; partial work on branch `held/bugfix-28-shop-shelves-partial`.

## Very low


## Held until a condition is met (may start without asking once it is)

- (moved to lane `mapshape`, now running) `dungeonshape` 05 (`work/queue/mapshape/01.opus.exact-shape-all-map-types.md`), owner 2026-12-03: exact-shape
  collision for towns (roofs first), dungeon exteriors and wilderness slopes, consolidated into one converter core.
  Held until `dungeonshape` 04 (no invisible walls) is verified.

25. `townoverhangs` 01 (`work/queue/townoverhangs/held/01.opus.town-overhang-3d-floors.md`): solid tops for town
   overhangs. Held until the owner reads the `mapgen` 01 proposal, which may solve it another way. May also be
   overtaken by `dungeonshape` 02.
