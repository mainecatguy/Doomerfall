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

## Urgent

- [Audit the new gun drawing code, then make the simple speed-ups](queue/gunflash/02.opus.audit-and-simple-speedups.md): a readability audit with fixes, simple optimisations, and worst-case times. No speed target. (**urgent**, lane `gunflash`, approved 2026-12-13)

## Critical

- [Shells: slugs, fine buck and sand](queue/ammotypes/02.opus.shells.md): Steel Slugs, Dwemer Centurion Slugs, Fine Buckshot (Moonstone), Adamantium Penetrators and Ebony Sand. (**critical**, lane `ammotypes`, approved 2026-12-13)
- [A projectile keeps the damage bonus of the gun and ammo that fired it](queue/projectiletag/02.opus.damage-from-the-tag.md): switching guns or ammo no longer changes the damage of a projectile already in the air. (**critical**, lane `projectiletag`, approved 2026-12-13)
- [Bullets: Gemini Rounds, Small Gauge and Black Powder](queue/ammobullets/03.opus.bullets.md): Gemini Rounds (Moonstone), Orichalcum Small Gauge and Ebony Black Powder. (**critical**, lane `ammobullets`, approved 2026-12-13)
- [Each ammo sounds different](queue/ammosounds/05.opus.sounds.md): each ammo changes the gun's own shot: volume, pitch, bass and treble. (**critical**, lane `ammosounds`, approved 2026-12-13)

## High

- [The test bot finds its way to people, items, enemies and exits](queue/questbotb/02.opus.find-and-reach-things.md): one command takes the bot to a quest person, item, enemy or exit, in dungeons, towns and buildings. (**high**, lane `questbotb`, approved 2026-12-13)

## Held until a condition is met

- [Work out the slow parts of gun drawing ahead of time](queue/gunflash/held/03.opus.precalculate.md): precalculate metal, wood, barrel alignment and heat glow, with fast data structures and very clean code. 20 ms is not expected yet. (**urgent**, lane `gunflash`, approved 2026-12-13, held: waits on gunflash 02)
- [Draw the guns on the graphics card](queue/gunflash/held/04.opus.gpu.md): move the work to the GPU as far as possible, aiming for under 20 ms, and check every pixel against the Python. (**urgent**, lane `gunflash`, approved 2026-12-13, held: waits on gunflash 03)
- [Ammo that pierces, bleeds, burns and fragments](queue/ammotypes/held/04.opus.effects.md): penetration, bleeding, burning and fragments, for shells and bullets. (**critical**, lane `ammotypes`, approved 2026-12-14, held: ammotypes 02 and 03 must be merged first)
- [Review when gun drawing is precalculated, where it's stored, and how it stays correct](queue/gunflash/held/05.opus.review-the-precalculations.md): a report for the owner on when the precalculations are made, where they are kept, and how they are maintained and invalidated. (**critical**, lane `gunflash`, approved 2026-12-14, held: gunflash 01 to 04 must be merged first)
- [The new ammos have names and descriptions](queue/ammotypes/held/07.opus.names-and-text.md): names such as Steel Slugs and Ebony Black Powder, item text, and the manual. (**critical**, lane `ammotypes`, approved 2026-12-14, held: ammotypes 04 must be merged first)
- [Review Black Powder on every bullet gun](queue/ammotypes/held/08.opus.review-black-powder-guns.md): try every bullet gun in DRLA and base Doom with Black Powder and report which ones behave oddly. (**critical**, lane `ammotypes`, approved 2026-12-13, held: ammotypes 03 must be merged into integration first)
- [Haiku plays the main quest dungeons, one at a time](queue/questbot/held/03.opus.haiku-plays-main-quest-dungeons.md): a Haiku player does each main quest dungeon from its own save, with a very powerful character, and reports what is broken. (**high**, lane `questbot`, approved 2026-12-13, held: questbot 01 and 02 must be merged into integration first)
- [Replay the main quest dungeons fast and out of sight](queue/questbot/held/04.opus.replay-the-main-quest.md): the dungeons Haiku finished play again by themselves, unseen and as fast as possible, as a weekly test. (**high**, lane `questbot`, approved 2026-12-13, held: questbot 03 must be merged into integration first)
- [Town overhangs: solid 3D floors so a levitating player can stand on them](queue/townoverhangs/held/01.opus.town-overhang-3d-floors.md): solid tops for town overhangs. Held until the owner reads the `mapgen` 01 proposal, which may solve it another way. May also be overtaken by `dungeonshape` 02. (lane `townoverhangs`)
- [Low: Daggerfall's save keeps a second copy of every shop shelf](queue/bugfix/held/28.sonnet.drop-duplicate-shop-shelves.md): Daggerfall's save stops keeping a second copy of shop shelves that the pile ledger holds. Making sure it won't break the game is part of the task; a report with no change is acceptable. **Paused (owner, 2026-12-06)**: a run was stopped after 3 minutes; partial work on branch `held/bugfix-28-shop-shelves-partial`. (**low**, lane `bugfix`, approved 2026-12-05)

## Finished running, waiting to be merged

- [Gun colours and ammo flashes in the engine, on a branch](queue/gunflash/ran/01.opus.port-to-engine.md): the Python splitter, gun colours and ammo flashes ported to UZDoom 1:1, clean and readable, not merged. (**urgent**, lane `gunflash`, approved 2026-12-13)
- [Groundwork for the new ammo types](queue/ammotypes/ran/01.opus.groundwork.md): each kind of ammo can have its own bonus for a material, one shared way for ammo to change a shot, and a list of the guns and their barrels. (**critical**, lane `ammotypes`, approved 2026-12-13)
- [Make projectile tagging its own reusable system](queue/projectiletag/ran/01.opus.own-system.md): a projectile tagging class with a small, clean engine extension, separate from the rest of Doomerfall so another mod can use it. (**critical**, lane `projectiletag`, approved 2026-12-13)
- [heat 02: per-gun heat values, thermal pulse and BFG burst, as a play-test batch](queue/heat/ran/02.opus.per-gun-heat-test-batch.md): (**high**, owner asked 2026-12-10): per-gun heat values, thermal pulse and BFG burst from `work/refinement/heat-02-per-gun-heat-values.md`, as a play-test batch in `review/heat-02`. (**high**, lane `heat`, approved 2026-12-10)
- [The test bot reads and answers Daggerfall windows](queue/questbot/ran/01.opus.read-and-answer-windows.md): the bot can read any Daggerfall window as text, answer it, and see its active quests. (**high**, lane `questbot`, approved 2026-12-13)
- [Letting go of the trigger resets the Automatics burst bonus](queue/burstreset/ran/01.opus.letting-go-resets-the-burst.md): the burst bonus resets the moment the player lets go of the trigger, and never while it is held. (**very low**, lane `burstreset`, approved 2026-12-13)
