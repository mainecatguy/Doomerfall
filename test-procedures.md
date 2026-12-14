# Test procedures

Which tests run when, and who runs them. The orchestrator (Manager) owns this file and every test in it: it runs them
through merge agents and files a bug card when one fails. Tests that only a person can judge go on play-test lists in
the task notes instead.

## Every merge batch (merge agent, before the Manager lands it)

The common checks every batch has used since batch 21:

- Bindings up to date: `python bridge/generate_bindings.py --check`.
- UZDoom starts: `uzdoom.exe -iwad <wad> -norun -nosound -stdout` exits with 1337.
- Stock Doom is unchanged: `e1m1_check.py` (for example `tools/enchantedguns/e1m1_check.py`), plain and with DRLA.
- Rules test PASS.
- Paired New Game, dungeon arrival, save and load on the staged build (`quiet_console.py newgame`).
- Each merged card's own tests, as named in its notes.

Saves from older versions do not need to load (owner, 2026-12-02: pre-release).

## When a batch touches weapons, damage, perks or enchantments

- **Gun sweep** (built by `qabot` 02, not yet available): the bot in god mode fires every gun (stock, DRLA, enchanted)
  at a test monster and reports crashes, script errors, and guns that deal no damage or the wrong damage. Run it on the
  staged build of any batch that changes weapon, damage, perk, skill or enchantment code. Run it overnight (2AM to
  7AM) if it is long.
- Also run a full sweep about once a week if any batch merged that week, to catch regressions the file check missed.
  Skip it in weeks with no merges. (Owner, 2026-12-02: "not every night"; how often is still open.)

## Weekly: main quest health (owner, 2026-12-04)

Once a week, on the integration build, run the main quest stage run (`tools/mainquest/mainquest_run.py`, mainquest 02).
It drives every main quest script (`_BRISIEN`, `S0000001` to the endings, `S0000999` backbone) in one minimized
paired session started on the City of Daggerfall's town map, and prints a blockers list per stage with the log it came from. From the repo
root, after building Daggerfall Unity (AGENTS.md, Building):

```
python tools/mainquest/mainquest_run.py build          # this checkout's UZDoom, bridge, launcher (*-mainquest)
python tools/mainquest/mainquest_run.py assemble       # review/mainquest-run
python tools/mainquest/mainquest_run.py run all        # every stage starts and places its world (about 3 minutes)
python tools/mainquest/mainquest_run.py run all --enter --name enter   # also Doom enters each stage's dungeon (about 10 minutes; one
                                                                       # pass of starts, then a pass of moves, under +god)
python tools/mainquest/mainquest_run.py run all --steps --name steps   # also steps every stage's tasks (about 20 minutes,
                                                                       # three sessions; the weekly run)
python tools/mainquest/mainquest_run.py newgame        # a real New Game, then _BRISIEN and S0000001 played on (about 4 minutes)
python tools/mainquest/mainquest_run.py check          # DOOM.WAD E1M1, stock and with DRLA
```

Weekly: `run all --enter --name enter`, `run all --steps --name steps`, `newgame` and `check`, about 40 minutes in all.
`run` exits 1 when a stage has a blocker that `tools/mainquest/baseline.txt` does not list (empty on 2026-12-12), or the
run did not finish or stalled. A Doom move slower than 60 s is printed as a warning. Compare the tables with last week's
(the first ones are in `work/notes/20261212-154909.md` and `work/notes/20261212-171357.md`); a new blocker is a
regression and gets a bug card. `table` prints each stage's world steps without the game, `steps` the tasks `--steps`
sets.

What it covers: each stage starts, its places resolve to real sites with quest markers, and Doom can enter each
stage's dungeon (`--enter`). `--steps` then sets, one by one, each task a world event sets (accepting the offer,
clicking a person or item, delivering an item, killing a foe, arriving somewhere, a level gate), and logs what each
did: tasks it set in turn, quest items given or taken, people hidden, the next stage it started, each main quest video
(Daggerfall's video window must close on its own) and each quest move (Doom must follow). A Daggerfall error during a
step, a video that never closes or a move Doom never finishes is a blocker. After a stage moves the player, the
later stages run in a fresh session, since remote places pick from the player's region. `newgame` makes a character
through Daggerfall's wizard, then plays on in the quests the game itself started: `_BRISIEN`'s letter and Lady
Brisienna, the backbone's gate that starts `S0000001`, and `S0000001` into its crypt (a real quest move).
It does **not** test how the player reaches a step: walking to a person, finding an item or killing a foe in Doom
(the quest cards' runs cover those), nor the walk out of Privateer's Hold and travel between towns.

**Main quest dungeon replays (questbot 04).** Also weekly: replay every main quest dungeon a Haiku player finished, with no
model, unseen (private desktop, minimized), Doom at 4x speed:

```
python tools/mainquest/replay.py --break mq05     # every dungeon in tools/mainquest/replays/, plus mq05 broken on purpose
```

About 1 minute in all (2026-12-14: mq05 and mq10, about 18 and 21 s each, about 9 s of that the load; the broken mq05
about 18 s). It needs the dungeon saves (`tools/mainquest/dungeon_saves.py`, about 1 minute each; remake them when the
save format or a dungeon conversion changes) and the questbot UZDoom build (`DDQA_BUILD`). It prints each dungeon as
passed or FAILED with where it stopped (a step that failed, or all steps ran and the goal was not met), and the
broken mq05 must say "FAILED as it should"; it exits 1 otherwise. Report: `review/questbot-mq/replay/report.txt`. It
checks what happened (the quest step was set, the item is carried), not timing. A new dungeon joins when a player
finishes it through `play_dungeon.py` (its `end` writes `tools/mainquest/replays/<id>.txt`).

## On a failure

The merge agent reports it. The Manager decides whether it came from the batch (fix before landing) or was already
there (a bug card goes to `work/refinement/` for the product owner). Do not land a batch that breaks a check that
passed before it.
