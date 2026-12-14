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

- [Kick with any weapon out](queue/keybinds/02.opus.kick-with-any-weapon.md): DRLA's kick pulled into our mod, usable with any weapon out while firing. After `keybinds` 01. (**high**, lane `keybinds`, approved 2026-12-13)
- [Doom's close key must not skip windows that need an answer](queue/answerwindows/01.sonnet.forced-answer-windows.md): Doom's close key can't skip a Daggerfall question that must be answered. (**high**, lane `answerwindows`, approved 2026-12-13)
- [Invisible walls in dungeons where Daggerfall has open air](queue/dungeonair/01.opus.invisible-walls-open-air.md): In some dungeon spots Doom's map is solid at body height where Daggerfall has open space, so the player hits a wall that isn't there. In the seven test dungeons 302 sampled spots did this on 2026-12-04, some in ... (**high**, lane `dungeonair`, approved 2026-12-13)

## Medium

- [Taking armor off by hotkey stops its enchantment](queue/hotkeyarmor/01.opus.hotkey-armor-enchantment.md): Taking a piece of armor off with a hotkey seems to leave its enchantment running, so putting it on and off could stack the effect. Found by reading the code and a test with a ring; not yet seen with armor in play. Check ... (**medium**, lane `hotkeyarmor`, approved 2026-12-13)
- [Proposal: the player launcher behaves like UZDoom](queue/launcher/02.opus.launcher-behaves-like-uzdoom.md): Report only: change nothing. (**medium**, lane `launcher`, approved 2026-12-13)
- [Spells on monsters survive saving and loading](queue/magic/10.opus.spells-on-monsters-survive-loading.md): A monster that is paralyzed, silenced, pacified or charmed should still be so after a save and load, with the same time left. Also check that titans and quest enemies are still immune to these spells after loading a ... (**medium**, lane `magic`, approved 2026-12-13)
- [Townspeople live and stop at real buildings, in as many places as intended](queue/townspeople/05.opus.real-homes-and-places.md): Two bugs found by the research (`work/notes/20261210-townspeople-research.md`, B1 and B2): (**medium**, lane `townspeople`, approved 2026-12-13)
- [Townspeople find their way on the real map](queue/townspeople/06.opus.paths-on-the-real-map.md): Townspeople plan their walks on Daggerfall's automap, which doesn't match the town you walk in: gates are sealed and some props count as open ground. Plan walks on the real converted town instead, and make the search ... (**medium**, lane `townspeople`, approved 2026-12-13)

## Medium-low

- [Townspeople climb or open a door when there's no other way](queue/townspeople/07.opus.climb-and-open-doors.md): When a townsperson has no ordinary path, they climb over what's in the way or open a door. Both cost a lot in the path search, so they are a last resort. The player sees them do it. (**medium-low**, lane `townspeople`, approved 2026-12-13)

## Low

- [Cell bars in Privateer's Hold don't stop you](queue/dungeonair/02.opus.privateers-hold-bars.md): The player walks straight through the iron bars of a cell in Privateer's Hold (the owner's screenshot, 2026-12-06: a wooden beam over a row of thin dark posts, in a stone room). Make bars like these solid for the player ... (**low**, lane `dungeonair`, approved 2026-12-13)

## Held until a condition is met

- [Monster hits use Daggerfall's resistances by damage type](queue/armor/held/01.opus.damage-types.md): Each monster hit on the player carries a damage type, and Daggerfall's matching resistance reduces it. (**high**, lane `armor`, approved 2026-12-13, held: approved, but waiting for the owner to say what type the Cacodemon's other half is (work/questions/20261213-cacodemon-other-half.md))
- [Armor reduces physical damage](queue/armor/held/02.opus.armor-and-physical-resistance.md): Daggerfall armor does nothing against Doom monsters today. Make it cut physical damage, and make Frost resistance count as physical resistance. (**high**, lane `armor`, approved 2026-12-13, held: approved, runs after armor 01, which waits on the Cacodemon question)
- [Fire damage and resistance are called Thermal](queue/armor/held/03.opus.thermal-label.md): Change the name everywhere the player sees it: character sheet, class creation, spell and enchantment names and descriptions, potions, item text and the manual. Only the label changes; saves and Daggerfall's internal ... (**medium**, lane `armor`, approved 2026-12-13, held: approved, runs after armor 01, which waits on the Cacodemon question)
- [Town overhangs: solid 3D floors so a levitating player can stand on them](queue/townoverhangs/held/01.opus.town-overhang-3d-floors.md): solid tops for town overhangs. Held until the owner reads the `mapgen` 01 proposal, which may solve it another way. May also be overtaken by `dungeonshape` 02. (lane `townoverhangs`)
- [Low: Daggerfall's save keeps a second copy of every shop shelf](queue/bugfix/held/28.sonnet.drop-duplicate-shop-shelves.md): Daggerfall's save stops keeping a second copy of shop shelves that the pile ledger holds. Making sure it won't break the game is part of the task; a report with no change is acceptable. **Paused (owner, 2026-12-06)**: a run was stopped after 3 minutes; partial work on branch `held/bugfix-28-shop-shelves-partial`. (**low**, lane `bugfix`, approved 2026-12-05)

## Finished running, waiting to be merged

- [heat 02: per-gun heat values, thermal pulse and BFG burst, as a play-test batch](queue/heat/ran/02.opus.per-gun-heat-test-batch.md): (**high**, owner asked 2026-12-10): per-gun heat values, thermal pulse and BFG burst from `work/refinement/heat-02-per-gun-heat-values.md`, as a play-test batch in `review/heat-02`. (**high**, lane `heat`, approved 2026-12-10)
- [Default keys](queue/keybinds/ran/01.opus.default-keys.md): the owner's default key layout. (**high**, lane `keybinds`, approved 2026-12-13)
- [Pauses in sync between Doom and Daggerfall](queue/pausesync/ran/01.opus.pause-sync.md): pauses stay in sync between Doom and Daggerfall. Builds what is clearly needed; anything debatable, such as how damage is passed, is reported for the owner to review. (**high**, lane `pausesync`, approved 2026-12-13)
