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

- [FlowCards opens as its own window, not a web page](queue/flowcards/05.opus.own-window.md): FlowCards starts from a shortcut and opens in its own app window; its server runs only while that window is open, so there is no address to remember and no old copies left running. (**high**, lane `flowcards`, approved 2026-12-15)
- [FlowCards: sending a card that others link to into Least Concern works](queue/flowcards/06.opus.least-concern-links.md): moving a backlog card into Least Concern in FlowCards is refused when another card links to it; the move should go through. (**high**, lane `flowcards`, approved 2026-12-15)

## Medium

- [Special flags are saved with each game](queue/extraction/03.opus.flags-saved-per-game.md): the special flags (for now only Extraction Playtest) belong to the game they were chosen for: a new game keeps the flags it started with, and loading any of its saves turns them back on. (**medium**, lane `extraction`, approved 2026-12-15)
- [Extraction Playtest: death takes what you carry, not what you own](queue/extractioninv/01.opus.death-takes-inventory-only.md): in Extraction Playtest, dying destroys the player's inventory (what they carry and wear) but not their possessions: bank, houses, ship and wagon stay. (**medium**, lane `extractioninv`, approved 2026-12-15)
- [Extraction Playtest: the dungeon start spot is clear of enemies](queue/extractionstart/01.opus.start-clear-of-enemies.md): the Extraction Playtest start spot in a dungeon has no enemy near it; if no such spot exists, enemies within 10 feet of the spot are killed before the player is dropped there. (**medium**, lane `extractionstart`, approved 2026-12-15)
- [FlowCards sorts cards by priority](queue/flowcards/07.opus.sort-by-priority.md): FlowCards lists cards by priority when cards have one. (**medium**, lane `flowcards`, approved 2026-12-15)

## Held until a condition is met

- [Armor reduces physical damage](queue/armor/held/02.opus.armor-and-physical-resistance.md): Approved by the owner, 2026-12-14. Model: opus. Lane: `armor` 02, after `armor` 01. (**high**, lane `armor`, approved 2026-12-14, held: waits for armor 01 (damage types))
- [Fire damage and resistance are called Thermal](queue/armor/held/03.opus.thermal-label.md): Approved by the owner, 2026-12-14. Model: opus. Lane: `armor` 03, after `armor` 01. (**medium**, lane `armor`, approved 2026-12-14, held: waits for armor 01 (damage types))
- [Town overhangs: solid 3D floors so a levitating player can stand on them](queue/townoverhangs/held/01.opus.town-overhang-3d-floors.md): solid tops for town overhangs. Held until the owner reads the `mapgen` 01 proposal, which may solve it another way. May also be overtaken by `dungeonshape` 02. (lane `townoverhangs`)
- [Low: Daggerfall's save keeps a second copy of every shop shelf](queue/bugfix/held/28.sonnet.drop-duplicate-shop-shelves.md): Daggerfall's save stops keeping a second copy of shop shelves that the pile ledger holds. Making sure it won't break the game is part of the task; a report with no change is acceptable. **Paused (owner, 2026-12-06)**: a run was stopped after 3 minutes; partial work on branch `held/bugfix-28-shop-shelves-partial`. (**low**, lane `bugfix`, approved 2026-12-05)

## Finished running, waiting to be merged

- [heat 02: per-gun heat values, thermal pulse and BFG burst, as a play-test batch](queue/heat/ran/02.opus.per-gun-heat-test-batch.md): (**high**, owner asked 2026-12-10): per-gun heat values, thermal pulse and BFG burst from `work/refinement/heat-02-per-gun-heat-values.md`, as a play-test batch in `review/heat-02`. (**high**, lane `heat`, approved 2026-12-10)
- [Extraction Playtest: death sends you home and takes your items](queue/extraction/ran/01.opus.playtest-mode.md): a startup flag where death doesn't end the game: the player blacks out, loses every item except quest items, and wakes in Daggerfall or their homebase. No saving or loading. (**medium**, lane `extraction`, approved 2026-12-15)
- [Extraction Playtest: start somewhere in the dungeon with a way out](queue/extraction/ran/02.opus.dungeon-start.md): with the Extraction Playtest flag, entering a dungeon puts the player at a fixed spot in it that has been checked to have a path to the entrance. (**medium**, lane `extraction`, approved 2026-12-15)
