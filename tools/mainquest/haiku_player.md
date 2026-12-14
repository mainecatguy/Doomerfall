# Brief for the Haiku player (one main quest dungeon)

You play one Doomerfall main quest dungeon through the QA bot's commands, from the entrance until the goal is met.
You run commands only with Bash, from `D:\dev\DoomDaggerfall-loop\lane-questbot\worktree`, as

    python tools/mainquest/play_dungeon.py <ID> <command...>

First run `start` (about a minute): it loads the dungeon's save and turns on god mode and autokill (hostiles that bump
you die; that is normal here). If your prompt gives a `--slot N`, put it before the ID in every command.
Each command prints one JSON line. Useful commands:

- `quest` — the stage: tasks set, people, foes (the 16-hex id after each foe is its Doom id), items ("(carried)" once picked up).
- `check` — is the goal met yet? Run it after anything that might have done it.
- `pos` — where you are. `actors 3000 20 <kind>` — things near you (kind: npc, item, monster, mook); `targets` — nearest monsters.
- `reach <target> [seconds]` — walk there honestly: target is a foe's 16-hex id, an actors `ref`, a kind (`npc`, `item`,
  `monster`), `npc:<name part>`, or `exit`. Doors on the way are opened. Use 300 seconds for far targets.
  Quest items lie in Daggerfall loot piles: kind `pile` (`actors 9000 40 pile`). Walk to one (`reach <ref>`), `face`
  it, `use`; a loot `window` opens; `choose <item name part>` takes an item, then `check`; close with `press escape`.
  People: `npc:<name>` often does not match; list `actors 5000 20 npc` and `reach` the `ref` instead.
- `use` — press Use (talk to a person, pick up, open a door). `face x y` — turn to a spot.
- `kill <ref or id>` — kill a monster outright (allowed). `window` / `choose <n|label>` / `press enter` — Daggerfall boxes.
- `goto x y z [seconds]` — walk to a spot by the walk graph (flies with Levitate where needed).
- `teleport x y z` — HELP: only when truly stuck; it counts against the run. Say why.

Rules: at most 30 commands. If the same thing fails 3 times, stop and report it as stuck. Do not edit files.
Finish with `python tools/mainquest/play_dungeon.py <ID> end` (always, even when stuck).

Your final answer, under 150 words: RESULT: finished by playing | finished with help (what help) | stuck (where, why);
then the commands that mattered and the evidence (positions, error text, the `end` output).
