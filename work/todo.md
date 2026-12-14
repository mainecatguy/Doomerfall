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

## High

- [Check Doom's collision against Daggerfall's models, castles and other exteriors first](queue/collisioncheck/01.opus.collision-against-daggerfall-meshes.md): a report on holes, invisible walls and missing collision at castles, dungeon exteriors, towns and interiors, and on which converter each uses. (**high**, lane `collisioncheck`, approved 2026-12-14)
- [Invisible walls in dungeons where Daggerfall has open air](queue/dungeonair/01.opus.invisible-walls-open-air.md): Approved by the owner to investigate, 2026-12-14. Model: opus. Lane: `dungeonair` 01. (**high**, lane `dungeonair`, approved 2026-12-14)

## Medium

- [Taking armor off by hotkey stops its enchantment](queue/hotkeyarmor/01.opus.hotkey-armor-enchantment-stays-on.md): Approved by the owner, 2026-12-14. Model: opus. Lane: `hotkeyarmor` 01. (**medium**, lane `hotkeyarmor`, approved 2026-12-14)
- [Check that a killed overworld pack is still dead when you walk back](queue/outdoorpacks/03.sonnet.dead-pack-still-there-after-walking-back.md): kill a pack outdoors, walk a couple of kilometres away, walk back, and see the bodies. (**medium**, lane `outdoorpacks`, approved 2026-12-14)
- [Townspeople live and stop at real buildings, in as many places as intended](queue/townspeople/05.opus.real-homes-and-places.md): Approved by the owner, 2026-12-14. Model: opus. Lane: `townspeople` 05. (**medium**, lane `townspeople`, approved 2026-12-14)

## Held until a condition is met

- [Review when gun drawing is precalculated, where it's stored, and how it stays correct](queue/gunflash/held/05.opus.review-the-precalculations.md): a report for the owner on when the precalculations are made, where they are kept, and how they are maintained and invalidated. (**critical**, lane `gunflash`, approved 2026-12-14, held: gunflash 01 to 04 must be merged first)
- [Town overhangs: solid 3D floors so a levitating player can stand on them](queue/townoverhangs/held/01.opus.town-overhang-3d-floors.md): solid tops for town overhangs. Held until the owner reads the `mapgen` 01 proposal, which may solve it another way. May also be overtaken by `dungeonshape` 02. (lane `townoverhangs`)
- [Low: Daggerfall's save keeps a second copy of every shop shelf](queue/bugfix/held/28.sonnet.drop-duplicate-shop-shelves.md): Daggerfall's save stops keeping a second copy of shop shelves that the pile ledger holds. Making sure it won't break the game is part of the task; a report with no change is acceptable. **Paused (owner, 2026-12-06)**: a run was stopped after 3 minutes; partial work on branch `held/bugfix-28-shop-shelves-partial`. (**low**, lane `bugfix`, approved 2026-12-05)

## Finished running, waiting to be merged

- [Gun colours and ammo flashes in the engine, on a branch](queue/gunflash/ran/01.opus.port-to-engine.md): the Python splitter, gun colours and ammo flashes ported to UZDoom 1:1, clean and readable, not merged. (**urgent**, lane `gunflash`, approved 2026-12-13)
- [Audit the new gun drawing code, then make the simple speed-ups](queue/gunflash/ran/02.opus.audit-and-simple-speedups.md): a readability audit with fixes, simple optimisations, and worst-case times. No speed target. (**urgent**, lane `gunflash`, approved 2026-12-13)
- [Work out the slow parts of gun drawing ahead of time](queue/gunflash/ran/03.opus.precalculate.md): precalculate metal, wood, barrel alignment and heat glow, with fast data structures and very clean code. 20 ms is not expected yet. (**urgent**, lane `gunflash`, approved 2026-12-13)
- [heat 02: per-gun heat values, thermal pulse and BFG burst, as a play-test batch](queue/heat/ran/02.opus.per-gun-heat-test-batch.md): (**high**, owner asked 2026-12-10): per-gun heat values, thermal pulse and BFG burst from `work/refinement/heat-02-per-gun-heat-values.md`, as a play-test batch in `review/heat-02`. (**high**, lane `heat`, approved 2026-12-10)
