# Doomerfall

## What we are making

This software project combines Daggerfall Unity with UZDoom.

**Current status:** Early pre-alpha.

For gameplay work, see `gamedesign.md`. For planned design changes, see `architecture.md`. If you are not working on gameplay or designing a system, it is not necessary to review these files.

These pillars must survive every decision:

- **Daggerfall's world is the place the player visits. Daggerfall owns permanent state everywhere except the live state of the current area: the world, other places, inventory, quests, deaths, time, and saves. It also owns the game rules, character sheet, skills, resistances, and damage multipliers, and passes them to Doom for fast calculation.** What the player does stays done.
- **Doom owns moment-to-moment combat in the current area: monster positions and behavior, projectiles, the immediate environment, and the equipped weapon and its live ammo. It applies Daggerfall's rules when Daggerfall is running. Doom still runs without Daggerfall and keeps standard WAD support.**
- **Combat and movement are Doom Engine based.** Fast, real-time, and tactical. We will use the Doom Roguelike Arsenal Extended mod.

## Repository map

| Path | Contents |
|---|---|
| `UZDoom/` | Vendored UZDoom 5.0.3 source. Combat, movement, rendering, and collision. |
| `daggerfall-unity-master/` | Daggerfall Unity (Unity 2019.4.41f2). World, RPG rules, quests, UI, and saves. |
| `gamedesign.md` | Game design rules. Details in `gamedesign/` (for example `damage.md`, `hp.md`). `gamedesign/decisions.md` is the index of game designer decisions, with one detail file each in `gamedesign/decisions/`. |
| `manual.md` | Player manual: what players need to know. Add to it when a player-facing rule is decided or built. |
| `test-procedures.md` | Which tests run when, and who runs them. |
| `architecture.md` | Milestones, technical hurdles, and engine ownership. |
| `designgoals.md` | Original design goals. |
| `work/goal.md` | The current goal. Written with the owner and not committed. |
| `work/features.md` | Where every feature stands, and the open work on it. |
| `work/todo.md` | Owner-approved work that is ready to do automatically. The cards are in `work/queue/<lane>/`. |
| `work/backlog.md` | Work that needs owner input or depends on unfinished work, one line per file in `work/backlog/`. Open only the items you need. |
| `work/refinement/` | Draft cards the owner has not approved. |
| `work/planning/` | Items the owner sent to be planned: a worker writes a proposal and a card instead of building (`work/planning-worker.md`). The Planner chat's role is `work/planner.md`. |
| `work/proposals/` | Proposals written in planning, linked from cards' `Proposal:` lines. |
| `work/future-ideas.md` | Unplanned ideas for after the initial release. Never start these unless the owner asks. |
| `work/least-priority.md` | Known issues the owner says will almost certainly never be done, one file each in `work/least-priority/`. Never start these unless the owner asks. |
| `work/notes/` | Plans, findings, and play-test lists, one file per run. |
| `work/agent-reports/` | Raw questions and oversights from overnight agents, one file per run, until the note taker files them. Not committed. |
| `work/questions.md` | Open questions for the owner, one line per file in `work/questions/`. Not committed. |
| `work/oversights/` | Suspected bugs nobody has checked yet. |
| `art/` | Original custom art made for Doomerfall, listed in `art/README.md`. Our own work, so it may be committed. |
| `mods/doomerfall/src/sprites/` | Game-ready copies of the custom art, loaded by the Doomerfall mod. |
| `GameResources/` | Local copyrighted game data. |
| `GameMods/` | Local Doom mods. |
| `GameMods/ExtractedData/` | Extracted DRLA Arsenal, DRLA Monsters, and DRLAX PK3s. Look here to see what is in the mods. Read-only. |

## Work tracking

- **Adherence to your role and its process is not optional (owner, 2026-12-13).**
- If you are a manager or orchestrator, read `work/orchestrator.md`.
- If you are the product owner, read `work/product-owner.md`.
- If you create or change a card, whatever your role, read `work/product-owner.md` first and follow it (owner, 2026-12-13).
- **Todo** is ready: approved by the owner, needing no owner input, and depending only on finished work or earlier todo items. Automated loops take work only from `work/todo.md`.
- `todo.md`, `backlog.md`, `questions.md` and `suspectedoversights.md` are written by `scripts/tracking/tracking.py` from the item files. Never edit them by hand. Worker agents do not touch the tracking files at all.

## Engine ownership

- **Daggerfall owns:** world, time, travel, saves, stats, HP, death rules, status effects, quests, dialogue, economy, and Daggerfall's loot rolls.
- **UZDoom owns:** the window, input, movement physics, 3D rendering, collision, weapons, projectiles, monster AI, and combat HUD.
- **Shared by contract:** damage, inventory translation, spells, doors and locks, stealth, encounters, and loot creation. Doom may drop and place its own items, and what the player takes goes to Daggerfall's inventory. See `architecture.md`.

## Game design belongs to the owner

Claude makes ordinary engineering calls, and constrained judgment calls within a design the owner has provided. For example, given a drop table's tier and weapon-type rules, Claude can choose the individual weapon mappings.

Do not make wholesale game system design choices without the owner's preferences. This includes an engineering choice that would substantially change how the game plays. Finish what does not depend on the answer and ask the owner. If nothing useful remains, `BLOCKED` is an acceptable result. Do not guess to avoid it.

## Open questions for the owner

**Search for an answer before asking (owner, 2026-11-27).** Before raising a design question, search
`gamedesign/decisions.md` and the topic files in `gamedesign/` (grep for the topic; do not read them whole). Ask only
if you find no clear answer.

**Ask only real design questions.** Test: does it change how the game plays, even subtly? If not, it is an engineering call:
make it and note it. Write each question so the owner can answer without asking back, in two short parts:

- **The question,** in one or two plain sentences, with no card IDs or internal terms left unexplained.
- **Why I'm asking:** what came up that raised it, with any context you already have. Do not investigate just to fill this in.

Below those, list file names, run numbers, and where you already looked for the answer.

Ask an open question, not a menu: never "should it be A, B or C?" (owner, 2026-12-10). Do not give a preference. If you
know of a real problem, state it as a fact.

Worker agents never edit the question files. In an overnight run, report questions through the `questions` status field. Otherwise, put them in a "Questions for the owner" section of your final report.

## Suspected oversights

Report only major missed dependencies, missed gaps, or critical bugs that are outside your current task. Check `work/least-priority.md` first and do not report what is already listed there. Genuine but  minor issues may be reported. Give what is wrong, the evidence, what it could break, and your confidence. Do not investigate work that is not in the scope of your task.

In an overnight run, use the `oversights` status field. Otherwise, use a "Suspected oversights" section of your final report. Someone checks the claim against the code before it goes further, so name the file and function.

## Working rules

- **Hard rule: an owner instruction or correction applies to the case it was given for.** It becomes a standing rule only when the owner says to make it one. A short reply such as "sure" approves that one thing. Do not write it into rules, cards or memory as a general policy.
- **Hard rule: licensing is the owner's call.** Do what the owner asks with art and assets. Do not add copyright caveats, restrictions or workarounds to the request or to cards. The game data rule below still holds by default.
- Solve the assigned task and avoid unrelated refactors.
- Prefer the simplest approach that solves the problem.
- Inspect the real code and data before relying on an assumption.
- Report uncertainty and failed approaches honestly. A clear negative result is useful.
- When reasonable, keep complicated new code or complicated new systems decoupled from existing systems.
- Keep vendored engine changes small and easy to identify.
- Never write to the player's screen or game console, except for Daggerfall's messages, messages that inform the player, and output behind your own test flags. Diagnostics go through `DD_DebugPrintf` (C++) or `DDLog.Debug` (ZScript), which reach stdout and log files but not the player.
- Test hooks in game code are allowed behind a command-line flag, but use them sparingly. Put the test logic in its own file, such as a separate test component or a derived class, and keep the hook in a main class to a line or two, so agents reading that class do not load test code.
- Unless told to by the owner, never commit game data or files derived from it, including generated maps and textures. Generally, if game data is bundled with Daggerfall or Doom base wad, assume they will be included as separate resources the game installs, and pull from there.
- Code changes go to the `integration` branch. Agents never push to or merge into `main`. Only the owner does that.
- The project owner is one person on a limited budget. Avoid wasteful builds, broad searches, and unnecessary subagents.
- The owner may be using the computer. Start every program that opens a window through `python D:\dev\DoomDaggerfall\scripts\overnight\quiet_run.py --timeout <seconds> [--cwd <dir>] -- <program> <args>`. It runs the program and everything it starts on a private desktop the owner never see, that does not touch the mouse, and it adds `-noactivate -nosound` for UZDoom and `-dfmute` for Daggerfall Unity. A whole test script may be wrapped the same way. UZDoom pauses in background, so add `+i_pauseinbackground 0 +vid_activeinbackground 1 +vid_lowerinbackground 0`. Start paired games through the launcher with `--minimized`. Use `--user-desktop` only for something that cannot work on a private desktop, and say why in your notes. Minimized frame rates are not necessarily real performance. Routine launches need no checking. `tools/quiet_probe/quiet_probe.py` is only for finding out what reached the owner when something did. Between 2AM and 7AM, consider this rule relaxed.
- The author's display device is turned off at night.
- Keep in mind that your dev machine has an RTX 5080 and the fastest available solid state drive on the entire hardware market, so performances are an upper bound.
## Building

Run from the repo root. Build output stays outside the repo, in `../DoomDaggerfall-build`.

**UZDoom** (needs VS 2026 with C++ CMake tools, and Python 3):

```powershell
cmake -S UZDoom -B ../DoomDaggerfall-build/uzdoom -G "Visual Studio 18 2026" -A x64
cmake --build ../DoomDaggerfall-build/uzdoom --config Release --parallel 6
```

Startup check: run `uzdoom.exe -iwad <wad> -norun -nosound -stdout`. Exit code 1337 means success.

**Daggerfall Unity** (needs Unity 2019.4.41f2 on `PATH`). Build in windowed mode, because `-batchmode` fails its license check on this machine. A Unity window will open and close by itself. Close any editor using this project first.

```powershell
Start-Process Unity.exe -Wait -ArgumentList '-projectPath daggerfall-unity-master -buildTarget Win64 -executeMethod CliBuild.BuildWindows64 -logFile daggerfall-unity-master/Logs/cli-build.log'
```

Success means `daggerfall-unity-master/Logs/cli-build.log` contains `CliBuild result: Succeeded`. The game is written to `daggerfall-unity-master/Builds/Windows64/`, which git ignores.

**Unity licensing:** quiet_run handles it for every Unity editor launch. Never work around a license failure yourself (no signing in, manual activation, killing Hub or editing license files). If quiet_run still reports one, report `BLOCKED` with its output.

## Verification

Run the real thing whenever practical: build it, launch it, execute a test, or measure it. Claims should cite the command, log, file, or data that supports them. Anything only a human can judge, such as game feel or visual quality, goes on the play-test list in the task notes.
