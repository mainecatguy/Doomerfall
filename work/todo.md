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

- [FlowCards is an application you run: FlowCards.exe](queue/flowcards/08.opus.flowcards-exe.md): FlowCards becomes a self-contained application started by running FlowCards.exe in its folder, not through a shortcut or a Python script. (**high**, lane `flowcards`, approved 2026-12-15)
- [Approved cards can go to todo without a lane: work/queue/unlaned](queue/tracking/02.opus.unlaned-todo.md): a new todo folder, `work/queue/unlaned/`, holds owner-approved cards that have no lane yet; FlowCards' Todo sends cards there, and the orchestrator picks each one's lane and model. (**high**, lane `tracking`, approved 2026-12-15)

## Medium

- [Gameplay Mutators menu after character creation](queue/extraction/04.opus.gameplay-mutators-menu.md): the special flags move from the launcher's popup to a Gameplay Mutators menu shown after the player finishes their character, drawn like the quest log's scroll with checkboxes; for now its only option is Extraction Playtest. (**medium**, lane `extraction`, approved 2026-12-15)
- [Mutator: percent of random dungeons already known at game start](queue/extraction/05.opus.dungeons-known-at-start.md): Approved by the owner, 2026-12-15 ("do the cards now"). Model: opus. Lane: `extraction` 05, after `extraction` 04. Bridge kinds for this lane: 290-299. (**medium**, lane `extraction`, approved 2026-12-15)

## Held until a condition is met

- [Armor reduces physical damage](queue/armor/held/02.opus.armor-and-physical-resistance.md): Approved by the owner, 2026-12-14. Model: opus. Lane: `armor` 02, after `armor` 01. (**high**, lane `armor`, approved 2026-12-14, held: waits for armor 01 (damage types))
- [Fire damage and resistance are called Thermal](queue/armor/held/03.opus.thermal-label.md): Approved by the owner, 2026-12-14. Model: opus. Lane: `armor` 03, after `armor` 01. (**medium**, lane `armor`, approved 2026-12-14, held: waits for armor 01 (damage types))
- [Town overhangs: solid 3D floors so a levitating player can stand on them](queue/townoverhangs/held/01.opus.town-overhang-3d-floors.md): solid tops for town overhangs. Held until the owner reads the `mapgen` 01 proposal, which may solve it another way. May also be overtaken by `dungeonshape` 02. (lane `townoverhangs`)
- [Low: Daggerfall's save keeps a second copy of every shop shelf](queue/bugfix/held/28.sonnet.drop-duplicate-shop-shelves.md): Daggerfall's save stops keeping a second copy of shop shelves that the pile ledger holds. Making sure it won't break the game is part of the task; a report with no change is acceptable. **Paused (owner, 2026-12-06)**: a run was stopped after 3 minutes; partial work on branch `held/bugfix-28-shop-shelves-partial`. (**low**, lane `bugfix`, approved 2026-12-05)

## Finished running, waiting to be merged

- [heat 02: per-gun heat values, thermal pulse and BFG burst, as a play-test batch](queue/heat/ran/02.opus.per-gun-heat-test-batch.md): (**high**, owner asked 2026-12-10): per-gun heat values, thermal pulse and BFG burst from `work/refinement/heat-02-per-gun-heat-values.md`, as a play-test batch in `review/heat-02`. (**high**, lane `heat`, approved 2026-12-10)
