# Townspeople: crowding, loitering, and pathing on the real map (research, 2026-12-10)

Card: `work/refinement/townspeople-real-geometry-research.md`. Research only; no game code or data changed. The game
was not run: the code, the `long1` run logs, and an exact offline copy of the roster answered the questions.

## Method

`C:\Users\Patrick\AppData\Local\Temp\claude\s\299702102122\scratchpad\sim.py` reimplements `TownRoster`
(`Doomerfall/Townsfolk.cs`) in Python: the automap grid, sites, the seeded `Rng`, `MakePerson` and `BuildPlan`. It
reads the RMB blocks from `GameResources`. It leaves out door points and `ThroughDoors`, which move a person by a few
cells and change no counts. `crowdsim.py` counts, at given hours, how many people the schedule has standing outside each
building.

It matches the game exactly. For Gothway Garden it gives 81 people, 175 places and habits W28 H13 R25 N8 P4 G3, and the
first 12 people's homes, haunts and waking hours, all as `long1-df.log` logged them
(`D:\dev\DoomDaggerfall-loop\review\townspeople-doors\run\long1-df.log`, the `town: person` and `town: habits` lines).
For the City of Daggerfall it gives the logged 1200 people and 647 places. It only matched after one detail of the C#
code was copied (bug B1 below), which is good evidence that the copy is faithful.

## 2. Why about 20 people crowd one building

**Cause: every big town has 1200 people, and nearly all of their daytime outdoor time is spent within about 5 m of the
door of one of a few dozen shops and taverns.**

- **Population is capped at 1200, and an 8x8 city reaches the cap** (`Townsfolk.cs:187-192`: Daggerfall's density
  is spread over the whole town and then doubled). From 08h to 20h, 510 to 630 of those people are outside.
- **There are few places to go.** Haunts come only from the `work` list (every type up to Palace, taverns included)
  and the `taverns` list (`:171-180`). In the City of Daggerfall that is 62 work places, 20 of them taverns, against
  484 homes. Sentinel has 32 against 268 homes, and Wayrest 36 against 506. On average, 16.7 people name each non-home
  place in Daggerfall, and 41 of those 104 places are named by 20 or more people. Taverns are named the most (56 to
  174 people each), because a tavern is both a workplace and every worker's evening haunt (`:290`).
- **Everyone at a place stands in the same small patch.** An outdoor stretch puts the person at their anchor, a cell
  within ±3 cells (±4.8 m) of the door's street cell (`Anchor`, `:594-611`). Pacing goes at most 6 cells from there
  (`Wander`, `:613-627`). So all of a building's visitors share a patch about 10 m across.
- **Nearest of three from home** (`Near`, `:324-335`) favours the places nearest the middle of the residential
  blocks, which concentrates the load further.

Simulated people standing outside the single busiest building, one weekday (`crowdsim.py`, day 4000):

| Town | 08h | 10h | 12h | 14h | 16h | 18h | 20h | Buildings with 10 or more outside (by hour) |
|---|---|---|---|---|---|---|---|---|
| Daggerfall | 14 | 13 | 16 | 14 | 16 | 15 | 12 | 2-10 |
| Wayrest | 16 | 23 | 21 | 18 | 19 | 21 | 25 | 7-20 |
| Sentinel | 20 | 25 | 27 | 25 | 26 | 22 | 30 | 8-22 |
| Gothway Garden (81 people) | 6 | 5 | 6 | 5 | 5 | 5 | 5 | 0 |

Wayrest and Sentinel were simulated with a stand-in map id, which changes the seeds but not the structure. Most of
each crowd is the building's own workers (for example, 17 of 27 at Sentinel's weapon smith at 12h). People walking up
to or away from the door add to what the player sees. This matches the owner's report of about 20 people at one
building, and it happens at 5 to 20 buildings in a big city at once.

## 3. Why they loiter doing nothing

**Cause: in the schedule, "outside" is the activity itself. An outdoor stretch means standing at the anchor or pacing
one short line, and the plan gives most of the day to such stretches at the person's own few places.**

- **Workers spend the whole workday at the workplace, mostly out of doors.** Stop 0 lasts until `workEnd`, about
  17.5h (`:373`), so 11.0 game hours on average. It is cut into 0.4 to 1.4 h chunks, and each chunk is outdoors with
  the person's `outdoors` chance, 0.35 to 0.8 and 0.58 on average (`:401-405`). So a shopkeeper stands in front of
  their own shop for about 6 game hours a day instead of being inside. At 12h, 257 of the 568 people outside in
  Daggerfall are workers at their workplace, and 124 are homebodies outside their own house (outdoors chance 0.5 to
  0.95, `:297`).
- **What an outdoor stretch looks like** (`Pose`, `:512-534`). In 35% of stretches the person stands still on one
  spot, facing a random way, for the whole stretch (up to 1.4 game hours, about 7 real minutes at 12x). In the rest
  they walk to one random cell within 6 cells and back, with a 20 to 120 game-second pause at each end. In the log,
  2,200 of 5,309 visible `townrow` samples (41%) had zero speed.
- **Unbroken loitering at one spot:** median 0.9 game hours (about 4.5 real minutes), with 10% of cases 2.6 h or more,
  and the longest 11.8 h (`sim.py` over one day).
- **Nothing else happens.** There are no chores, no greetings or talk, no sitting or work poses, and no visits to
  market stalls, wells or benches. Doom shows Daggerfall's single idle record at 1 frame a second when the person stands
  (`UZDoom/src/dd_townsfolk.cpp:118-133`). So a crowd of 20 standing or shuffling at one door, many facing walls, reads
  as bugged.

## 4. Other problems found

- **B1, bug, confirmed: all of a person's haunt choices reuse the same random draws.** `TownRoster.Rng` is a struct,
  and `Near(Rng r, ...)` takes it by value (`:325`, `:337`), so each `Near` call starts from the same state and does
  not advance the caller's. In the logged data, every Roamer's first and third haunts are the same place (person 0:
  GeneralStore, House5, GeneralStore; also persons 2, 4 and 6). In the City of Daggerfall, 288 of 288 Roamers have
  only two distinct places, with the workplace weighted 2 to 1, and 38 of 38 guards patrol just 2 places instead of 4.
  This cuts variety and adds to the crowding at work places.
- **B2: door-less sites are used as homes and haunts.** These are cemetery walls (`20261210-gothway-yards-research.md`)
  and the "any site" haunt, which may be any place including Town23 pieces (`Near(r, p.home, Sites)`, `:280`, `:302`,
  `:310`, `:316`). In Daggerfall, 56 people have a Town23 haunt, and 30 of 647 places have no street door. The sweep
  logged 654 shows and hides at places with no street door.
- **B3: a failed path hides the walker for the whole walk** (`Route`, `:646-663`). In Gothway Garden, 53 walks
  had no path, all because of the automap's sealed cemetery. The person disappears at one door and reappears at the
  other.
- **B4: path search is slow.** `Search` (`:679-732`) uses a `Dictionary` and a `SortedSet<(float,int)>` over a grid of
  up to 512x512 cells, with up to 60,000 expansions. The City of Daggerfall two-day sweep took 31.5 s
  (`long1-df.log`, `Daggerfall city sweep took 31543 ms`) for about 10,500 walks over about 4,000 site pairs, plus the
  per-person anchor ends. That is roughly 2 to 5 ms per new search. This is an estimate: searches were not timed alone.
  Live play only searches paths for walks within 150 m, on the 0.5 s poll, and caches them, so a poll that starts
  several new walks costs about 10 to 20 ms on one frame. No hitch was measured.
- **B5: the automap grid does not match the map.** It blocks a 3-cell band per wall with no gate gaps, and a diamond
  around monuments (Gothway note). It also marks ground as walkable where the real map has props or steps, which
  doors and anchors already work around: only 78 of 158 Gothway door points lie on walkable ground (`town: doors` line).

## 1. Pathing on the real converted geometry

**The walkable data already exists.** The runtime town converter rasterizes every town into collision cells
(`tools/dungeon_converter/CityExport.cs:156-160`, `Collision.Rasterize`, 8-unit cells by default). It keeps a floor
height per open cell and removes cells the player cannot reach (`removed unreachable`, `kept regions`, `:192`). The
Doom map is built from this raster, so a grid taken from it matches Doom's collision exactly, gates included.

**Cost:**
- Build: rasterizing takes 2.13 s for the City of Daggerfall, and the converter already pays it
  (`work/notes/20261128-092351.md`, table 1d). Reducing it to a nav grid (open, and a floor step of at most 24 units
  to each neighbour) at 48 Doom units (= 64 Daggerfall units, the present cell) is one pass over the raster. That is an
  estimated few tens of ms, and 512x512 cells, about 256 KB raw, a few KB compressed, for the largest city.
- Search: with the same cell size, the search costs what it does today. Replacing the dictionaries and `SortedSet`
  with flat arrays and a binary heap should make each search several times faster. This is a common result, not
  measured here.
- Per frame: nothing new. The search stays on the 0.5 s poll, only for people near the player, and is cached.

**Real problems:**
1. **Getting the grid to Daggerfall.** The raster lives in the converter (.NET 9, modern C#) and is written to Doom's
   `T<group>.ddt` cache. Unity (C# 7.3) cannot run that code as it is. Options: (a) the converter writes the nav grid
   into the `.ddt` or a sidecar file, and Daggerfall reads it from the cache folder (the launcher passes the path);
   (b) Doom sends it over the bridge on arrival; (c) Daggerfall makes its own footprint raster from the RMB models
   (the Gothway note's option B). This duplicates the converter's work, and may not match Doom exactly.
2. **The grid can arrive late.** A town's roster is built on arrival, but its conversion may still be running. Until
   the grid exists, the automap grid has to serve as a fallback. When the real grid arrives, any cached path or anchor
   changes, so people on a walk could jump. A simple rule: switch only while the player is away from the town, or
   rebuild only the walks that have not started yet.
3. **Cell size and gate widths.** A 96 Daggerfall-unit gate (72 Doom units) is 1.5 cells of 64 units, so whether it
   stays open depends on how it lines up. Mark a cell walkable if a townsperson-sized body fits in its centre, using
   the 8-unit raster with a clearance distance, rather than "the whole cell is open". If gates still close, use
   32-unit cells, which costs about 4 times the search.
4. **Height.** Some reachable cells are rooftops and walltops (the converter keeps reachable roofs, since the player
   can levitate). The nav grid needs a step limit from the street, not "reachable".
5. **The same grid serves doors and anchors.** `TownDoors` door cells, `Anchor` and `Wander` should use it too, so
   nobody stands inside a prop.

## Proposed cards (for owner approval)

1. **townspeople-fix-near-rng (bug, no design input):** pass `Rng` by `ref` in both `Near` overloads, so Roamers get
   3 distinct places and guards 4. This changes every existing town's people (seeds then draw differently). Deaths are
   kept by id and index, which do not change. Small.
2. **townspeople-skip-doorless-sites (approved direction in the Gothway note, option A):** never use a site without a
   street door as a home, workplace or haunt, and drop Town23 pieces from the "any site" pool. Small.
3. **townspeople-workers-indoors (needs owner design):** at the workplace and at home, most time should be spent
   indoors. For example, a worker is outside at the workplace only for short breaks (5 to 15 minutes, about 10% of the
   workday), and a homebody's outdoor chance falls to 0.2 to 0.4. Expected effect: the people outside a busy building
   fall from about 20 to about 5. The owner picks the numbers.
4. **townspeople-spread-places (needs owner design):** scale the population to the number of places, or cap how
   many people may name one place as their workplace (for example 6 per shop and 12 per tavern), with the overflow
   going to the next nearest. Optionally add outdoor gathering points (wells, market stalls, fountains, benches and
   statues from the RMB flats and models) as haunts, so idle time is spread across the town instead of shop doors.
5. **townspeople-idle-variety (needs owner design):** what a person does when outside: face the building or a
   companion instead of a random angle, form small conversation groups of 2 to 3 who face each other, and take longer
   strolls to a nearby gathering point instead of pacing one line. Which of these does the owner want?
6. **townspeople-real-nav-grid (engineering, needs a choice between options 1a and 1b above):** the converter writes a
   nav grid made from its collision raster (64 Daggerfall-unit cells, a clearance test, a 24-unit step limit). Daggerfall
   uses it for `Walkable`, falls back to the automap grid until it is ready, and switches only while the player is away
   from the town. Done when the 53 Gothway no-path walks are 0 and a Daggerfall city sweep shows no walk through solid
   raster cells.
7. **townspeople-fast-search (engineering):** array-based A* with a binary heap, timed. Done when the Daggerfall
   two-day sweep is measured before and after, and no single live poll spends more than 2 ms on path searches.

Order: 1 and 2 are quick and independent. Card 3 removes most of the crowd, and 4 and 5 make what remains look alive.
Cards 6 and 7 fix walks through walls and hidden walkers.

## Not determined

- No live in-game measurement of crowd size in a big city. The numbers come from the exact offline copy of the
  schedule. The copy places people per building but not their exact positions, which also depend on door points.
- The cost of a single path search was not timed, only estimated from the sweep total.
- Which town the owner saw the crowd in (Gothway Garden peaks at about 6 per building, so probably a big city).
- Whether 64-unit cells keep every real gate open. This needs the converter raster for a few towns.
- Wayrest and Sentinel were simulated with a stand-in map id, so their exact people differ from the game.
