# Todo

Work that is ready to do automatically, sorted highest to lowest priority (owner, 2026-12-02: always keep it sorted).
Every item is approved by the owner, needs no owner input, and depends only on finished work or earlier items. Anything
else stays in `work/backlog.md`. Merged work is recorded in `CHANGELOG.md`, not here. Items waiting on owner input go
to `work/refinement/`.

## Rules

- Take the highest item that can start. Never take work from `work/backlog.md`.
- If an item turns out to need owner input, send it back (`python scripts/tracking/tracking.py move <card> refinement
  --why "..."`) and continue with the next item that does not depend on it.
- After each group of merges, run `python scripts/tracking/tracking.py finish <every card in it>` once.
- The manager merges verified work into `integration` without asking (owner, 2026-12-03). Do not merge to `main`, push, or make owner-level design
  choices.
- Pace weekly usage as `work/orchestrator.md`, "Usage limits", says. Stop if extra usage becomes enabled, two runs in a row fail to make verified progress,
  or the right next step is unclear.

<!-- Written by scripts/tracking/tracking.py from here down. Do not edit: change the item's own file. -->

## Held until a condition is met

- [Gun colours and ammo flashes in the engine, on a branch](queue/gunflash/held/01.opus.port-to-engine.md): the Python splitter, gun colours and ammo flashes ported to UZDoom 1:1, clean and readable, not merged. (lane `gunflash`, approved 2026-12-13, held: the branch material-tint-f14 must be merged into integration first. Also needs a priority from the owner.)
- [Audit the new gun drawing code, then make the simple speed-ups](queue/gunflash/held/02.opus.audit-and-simple-speedups.md): a readability audit with fixes, simple optimisations, and worst-case times. No speed target. (lane `gunflash`, approved 2026-12-13, held: waits on gunflash 01)
- [Work out the slow parts of gun drawing ahead of time](queue/gunflash/held/03.opus.precalculate.md): precalculate metal, wood, barrel alignment and heat glow, with fast data structures and very clean code. 20 ms is not expected yet. (lane `gunflash`, approved 2026-12-13, held: waits on gunflash 02)
- [Draw the guns on the graphics card](queue/gunflash/held/04.opus.gpu.md): move the work to the GPU as far as possible, aiming for under 20 ms, and check every pixel against the Python. (lane `gunflash`, approved 2026-12-13, held: waits on gunflash 03)
- [Town overhangs: solid 3D floors so a levitating player can stand on them](queue/townoverhangs/held/01.opus.town-overhang-3d-floors.md): solid tops for town overhangs. Held until the owner reads the `mapgen` 01 proposal, which may solve it another way. May also be overtaken by `dungeonshape` 02. (lane `townoverhangs`)
- [Low: Daggerfall's save keeps a second copy of every shop shelf](queue/bugfix/held/28.sonnet.drop-duplicate-shop-shelves.md): Daggerfall's save stops keeping a second copy of shop shelves that the pile ledger holds. Making sure it won't break the game is part of the task; a report with no change is acceptable. **Paused (owner, 2026-12-06)**: a run was stopped after 3 minutes; partial work on branch `held/bugfix-28-shop-shelves-partial`. (**low**, lane `bugfix`, approved 2026-12-05)

## Finished running, waiting to be merged

- [heat 02: per-gun heat values, thermal pulse and BFG burst, as a play-test batch](queue/heat/ran/02.opus.per-gun-heat-test-batch.md): (**high**, owner asked 2026-12-10): per-gun heat values, thermal pulse and BFG burst from `work/refinement/heat-02-per-gun-heat-values.md`, as a play-test batch in `review/heat-02`. (**high**, lane `heat`, approved 2026-12-10)
- [Default keys](queue/keybinds/ran/01.opus.default-keys.md): the owner's default key layout. (**high**, lane `keybinds`, approved 2026-12-13)
- [Kick with any weapon out](queue/keybinds/ran/02.opus.kick-with-any-weapon.md): DRLA's kick pulled into our mod, usable with any weapon out while firing. After `keybinds` 01. (**high**, lane `keybinds`, approved 2026-12-13)
- [Pauses in sync between Doom and Daggerfall](queue/pausesync/ran/01.opus.pause-sync.md): pauses stay in sync between Doom and Daggerfall. Builds what is clearly needed; anything debatable, such as how damage is passed, is reported for the owner to review. (**high**, lane `pausesync`, approved 2026-12-13)
- [Doom's close key must not skip windows that need an answer](queue/answerwindows/ran/01.sonnet.forced-answer-windows.md): Doom's close key can't skip a Daggerfall question that must be answered. (**high**, lane `answerwindows`, approved 2026-12-13)
