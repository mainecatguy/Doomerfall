# 2026-12-04: Outdoor packs are a grid of wandering packs; dead packs stay dead forever

**Verdict: Owner decided.** A 1.0 feature. Replaces the time-window design of `bugfix` 05b run 20261204-192912
(packs rolled per 144-minute window with a 2.4-4.8 game hour life).

- The world is cut into grid cells. A hash of the cell decides whether it holds a pack and what it is (with the area
  level, through the encounter planner). Nothing is registered or stored for an untouched pack.
- A pack's position is its cell's centre plus a few periodic functions of game time (for example sums of sine waves with
  periods and phases from the cell's hash), so it wanders continuously and its position at any time can be computed
  without history. A query takes (location, game time) and evaluates only the cells within reach.
- Packs never expire. **A pack the player kills stays dead forever**, so clearing a region's packs leaves it cleared: a
  feeling of progression and part of object permanence. Touched packs are stored by their cell id in the existing
  monster id and save codec.
- **Removing corpses never forgets that the monsters are dead.** Corpse decay removes the body only.
- Fast travel still rolls Daggerfall-style encounters that can interrupt it (separate system).

## Addition (owner, 2026-12-04, same day): large wander range

Each grid cell still gets one pack, but packs wander a fairly large area: up to 25 grid cells from their own cell. Packs
then gather in clumps in interesting ways, while a player who tries can still clear a region out.

## Method (owner, 2026-12-04, same day): herds

Packs move as herds. Cells are grouped into blocks (for example 8x8 cells); every pack in a block shares one large, slow
periodic wave that carries the herd up to about 25 cells, and each pack adds a small wave of its own (a cell or two).
Neighbouring herds drift independently, which gives the clumps and gaps. A query takes each block within reach,
subtracts that herd's offset at the given time from the location, and evaluates only the few cells that could be near.

## Density, speed, precision (owner, 2026-12-04, same day)

- Density fairly high: encounters fairly frequent, as in the old builds and unlike vanilla Daggerfall; about half the
  pack density of the old builds. (Not "Daggerfall's standing rate".)
- Packs wander at less than walking pace, about half a monster's walking speed.
- If the 64-bit id is too coarse for outdoor positions, the agent works it out and may propose extra bits.
- The agent may make reasonable decisions building this, and reports every decision it had to make.
- "Old builds" means the very oldest placeholder outdoor monster system (a random Doom-side encounter system that placed
  packs, about a week ago); the agent finds it and measures it.
- At most 32 extra bits of data per enemy; more needs a report back. The system must be efficient in space and
  performance, or the agent reports that it cannot be.
  (Owner fallback: if measuring the old system is really hard, the old rate was about one pack per 250 m traveled.)
  (Owner, same day: the method and numbers above are recommendations; the agent has latitude for good engineering decisions. Firm: places not windows, packs never expire, dead stay dead, 32-bit cap, efficiency.)
