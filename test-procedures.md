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
python tools/mainquest/mainquest_run.py newgame        # a real New Game: Daggerfall starts _BRISIEN (about 2 minutes)
python tools/mainquest/mainquest_run.py check          # DOOM.WAD E1M1, stock and with DRLA
```

`run` exits 1 when a stage has a blocker that `tools/mainquest/baseline.txt` does not list (empty on 2026-12-12), or the
run did not finish. A Doom move slower than 60 s is printed as a warning. Compare the table with last week's (the first one is in
`work/notes/20261212-154909.md`); a new blocker is a regression and gets a bug card. `table` prints each stage's
world steps without the game.

What it covers: each stage starts, its places resolve to real sites with quest markers, and Doom can enter each
stage's dungeon. It does **not** advance a stage's tasks: NPC talk, deliveries, kills and the main quest videos are not
tested by it (mainquest 02 notes, "Blockers list").

## On a failure

The merge agent reports it. The Manager decides whether it came from the batch (fix before landing) or was already
there (a bug card goes to `work/refinement/` for the product owner). Do not land a batch that breaks a check that
passed before it.
