# Daggerfall owns permanent location state

Read D:\dev\DoomDaggerfall\AGENTS.md first.

## Goal
The game never forgets what the player did in a location. Move that history's authority from Doom's saves to
Daggerfall's save data, in a stable format that survives engine and mod updates.

## The owner's decisions
- Persistence is total, with no Daggerfall dungeon resets or respawns (2026-11-23). Turning off Daggerfall's reset
  and respawn code is a separate backlog item, "Turn off Daggerfall's resets and respawns". Do not do it here.
- Monster packs come from fixed seeds, so store only what changed, such as deaths, drops, pickups, and unlocked doors.
- Keep it separate from Doom's save snapshots.
- Do not carry over history from older saves. Only test saves exist (2026-11-24).

## What exists today
Doom's world table holds location history (touched monsters, corpses, drops) and stores it in Doom saves. Daggerfall
records Doom monster deaths in its death ledger.

## What to build
- List everything the world table holds.
- Store the history in Daggerfall's save data, keyed by location, and make Doom read it on load and entry.

## What must stay true
- Nothing the player did is lost or duplicated across save, load, re-entry, and an engine rebuild.
- Bundled saves keep working.
- Coordinate with the encounter lane: it stores mook deaths by ID. Use the same IDs.

## How to prove it
In a paired session through the launcher with `--minimized`, kill monsters, take and drop items, and open doors in a
dungeon and a town. Save, quit, rebuild Doom's map cache, load, and show everything is as left.

## Working rules
- New branch from `integration` in a named worktree. Commit there and do not merge.
- Short timeouts, stop on a fatal error.
- New bridge kinds: edit `bridge/doomerfall_bridge.h` and run `python bridge/generate_bindings.py`. Check
  `work/orchestrator.md` for numbers in use.
- Design questions go to the owner through the questions field.

## When you finish
Write `work/notes/<task>.md` with the commands, what moved, and a play-test list.
