# Load-time fixes 1-5: plan and context (2026-11-28)

This is the context for the `loadspeed` refinement cards
(`work/refinement/loadspeed-01.md`, `-02.md` and `-03.md`). It condenses the `loadprofile` reports
(`work/notes/20261128-092351.md` and part 2, `work/notes/20261128-113243.md`, both on branch
`agent/loadprofile-20261128-113243`) down to the five fixes the owner chose.

Owner (2026-11-28), after reading the condensed report and the estimates: "go ahead and write this up as a detailed
set of changes we would like to make to do 1-5". Earlier the same day: "we need to get loading times down next".
Finer collision grids are on hold until conversion is faster
(`gamedesign/decisions/20261128-collision-shotgun-owner.md`).

## Why these five

A door the player walks into without a prefetch waits for the whole dungeon conversion, then UZDoom's map load. The
part-2 paired run found that Daggerfall Unity and the bridge add only about 0.3 s to that wait, because Daggerfall's
own transition runs while UZDoom loads. So the wait is almost entirely the converter plus UZDoom.

Measured on a busy machine (other lanes running), in seconds. Wall time matched CPU time, so each stage's share holds.
Absolute times are probably 15-25% high.

| case | converter | UZDoom load | of the converter, location lookups |
|---|---|---|---|
| Scourg Barrow 701948302, default grid | 20.8 (14.6 in the part-2 paired run) | 1.7 | 9.7 (47%) |
| Wayrest 630439035, default grid | 30.0 | 0.8 | 20.0 (67%) |
| City of Daggerfall 9183, raster 8 | 13.1 | 3.8 | 8.8 (`WorldTerrain.Load`) |
| City of Daggerfall 9183, raster 4 | 19.7 | 7.5 | 8.1 (`WorldTerrain.Load`) |

The town prefetch (`dd_treadmill.cpp:2186-2199`, doors within 768 units) often starts a dungeon conversion before the
player reaches the door. A player who loads a save next to a door gets no head start.

## Estimated result of fixes 1-5

These are estimates from the measured stage times. Each card measures its own before and after.

| case | now (converter + engine) | after 1-5 |
|---|---|---|
| Scourg Barrow, default grid | about 22.5 s | about 8.5 s |
| Wayrest, default grid | about 31 s | about 6.5 s |
| City of Daggerfall, raster 8 | about 17 s | about 7 s |
| City of Daggerfall, raster 4 | about 27 s | about 13 s |

After these fixes, writing the map text is the largest remaining dungeon stage. For towns, UZDoom's own load is the
larger half (node build, DFMesh loaded twice, native setup after `SpawnSpecials`). Those are later fixes 6-9 and are
not in scope.

## The five fixes

Line numbers are from the profiling branch and may have shifted slightly. The function names are reliable.

### Fix 1: dungeon location lookup (card 01). Saves about 9-20 s per door.

- **Root cause.** `MapsFile.GetLocation` (vendored Daggerfall Unity, `Assets/Scripts/API/MapsFile.cs:754`) calls
  `LoadRegion` (`MapsFile.cs:652`) on every call. `LoadRegion` has no "already loaded" check: it copies the region's
  four BSA records again and re-parses all of the region's map names and its map table. Calling `GetLocation` for
  every location in a region therefore re-parses that region once per location.
- **Parent process.** `RuntimeDungeon.cs` (`RunRuntimeDungeon`, about lines 40-52) calls `GetLocation` on every
  location in the world (about 15,000). It never stops early, because it checks that exactly one dungeon matches.
- **The map and mesh child processes** each find the dungeon again with `Program.cs` `FindDungeon` (about lines
  217-235), using `#<map id>`. In id mode they call `GetLocation` on every location before checking the id. They stop
  at the match, so a dungeon late in MAPS.BSA (Wayrest) pays about 5-6 s per child.
- **The fix.** Match on `region.MapTable[l].MapId`, which `LoadRegion` has already parsed, and call `GetLocation` only
  for the matching location. That location still needs `GetLocation` itself, because it applies
  `UseSmallerDungeon`/`GenerateSmallerDungeon` and sets `HasDungeon`. Then pass the region and location index from the
  parent to both children, so they skip the search entirely. Each child still opens MAPS.BSA once.
- The parent's "exactly one match" check still works on map table ids. `HasDungeon` comes from the location record,
  so either confirm candidates with one `GetLocation` each (there are only a few), or check that this gives the same
  answer on all dungeons.
- **Not in scope.** Merging the three processes into one. They are separate because the converter keeps per-conversion
  state in statics (comment in `RunRuntimeDungeon`). Running map and mesh in parallel is fix 6, also not in scope.

### Fix 2: town world index (card 01). Saves about 8 s per town conversion.

- `WorldTerrain.Load` (`WorldTerrain.cs:39-53`) calls `GetLocation` for every location in the world. It needs each
  location's exterior width and height, its RMB block names (`GetRmbBlockName`, for block bounds) and
  `HasCustomLocationPosition`. So unlike fix 1, it really does need every location's exterior data, and only the
  repeated region re-parse is waste.
- **Options**, which are the worker's engineering call:
  - (a) Stop the re-parse when the region is already loaded. The simplest version is a guard in `MapsFile.LoadRegion`.
    That edits vendored Daggerfall Unity code, which is compiled into both the converter (`DungeonConverter.csproj`
    links `MapsFile.cs`) and the game. AGENTS.md allows small, clearly marked vendored changes. Watch
    `autoDiscardValue`/`DiscardRegion`, which free the previous region.
  - (b) A converter-side reader that loads each region once and reads all its locations.
  - (c) Cache the world index on disk. It is the same for every town.
  - (a) or (b) helps every caller. (c) also removes the remaining cost of reading each location.
- The same fix probably speeds up other converter tools that loop over every location (`ListMain`,
  `ListDungeonTypes`). Nice to have, not required.

### Fix 3: city rasterize (card 03). Saves about 1.5 s at raster 8 and 6-7 s at raster 4.

- `Collision.Rasterize` (`CityExport.cs`, about lines 1200-1250): for each collider triangle, it walks every cell of
  the triangle's bounding box and clips the triangle against that cell with four Sutherland-Hodgman passes (`Clip`).
  For long diagonal walls and roofs, most cells in the box miss the triangle. Halving the cell size quadruples the
  cells, which is why raster 4 takes about 4x as long. It is single-threaded and allocates a `List` per hit cell.
- **Suggested fix:** clip each triangle to one row strip, then walk only the x span the clipped strip covers.
  Threading by site or by row band is also open. Either way, the rows must be merged in a fixed order.
- **Risk:** a different clip order can change floating-point results slightly, so the output may stop being
  byte-identical. If it does, the worker reports the size and location of the difference and stops. A collision
  change is not accepted silently.

### Fix 4: skip diagnostics on the runtime path (card 02). Saves about 1.3-2.5 s per door.

- After the WAD is written, the map step still writes the water probes (`WriteWaterProbes`) and the stats report
  (`WriteStats`, which runs the leak audit `AuditEdges` over hundreds of thousands of route links). See `Program.cs`,
  about lines 180-192. `RunRuntimeDungeon` reads only the WAD, `DFMESH` from the mesh package and the door lumps.
- The runtime map step is currently launched without a runtime flag (`Step()` passes only the common arguments), so
  the parent must start passing one. `--runtime-dungeon` already exists for the mesh step.
- Many test tools read `.points.txt` and `.stats.txt` from normal (non-runtime) conversions: `check_map.py`,
  `run.py`, `reach_all.py`, `flat_check.py`, `frontier.py` and others. Keep both files on every non-runtime path. Only
  the runtime-group map step skips them.
- Optional, small: the mesh step writes every texture as a PNG into `_mesh.pk3` (`MeshExport.cs:195-207`, 70-90 ms),
  but the runtime path keeps only `DFMESH`.

### Fix 5: dungeon ceiling relief (card 02). Saves about 3 s per door.

- `LegalPositions` (`Parity.cs:246-266`, called from `RelieveCeilings`) walks every 8-unit column of the dungeon's
  whole bounding box, including the empty space between blocks. Each column gets a downward `FloorBelow` search, then
  at each floor an upward `Cast` and a `BodyBlocked` test. `Cast` (`Parity.cs:64`) allocates a new `HashSet<int>` for
  every ray. It is single-threaded. Profile: `RelieveCeilings` 12.7% of samples, `LegalPositions` 11.2%, `Cast`
  10.3%, plus HashSet growth.
- **Suggested fix:** skip columns no triangle covers (they cannot have a floor), reuse one set per thread in `Cast`,
  and run columns in parallel. `RelieveCeilings` must still produce the same result: merge per-thread results in a
  fixed order, or make sure the result does not depend on order.

## Requirements shared by every card

- **Output stays byte-identical.** No fix changes what the player gets. `tools/loadprofile/check_identical.py`
  compares the converter's output with an earlier commit's on a dungeon, a runtime dungeon group and a town. The 33
  dungeon test maps are the wider check.
- **Measured before and after on the same machine state**, with `tools/loadprofile/profile_convert.py` (stage marks
  from `Profile.cs`, enabled by `DD_PROFILE`). Other lanes make absolute times noisy, so compare runs taken
  back-to-back, or run when the machine is quiet.
- **Dependency.** The profiling tools (`tools/loadprofile/`, the `Prof.Mark` stage timer in
  `tools/dungeon_converter/Profile.cs`) are only on `agent/loadprofile-20261128-113243` and not yet in integration.
  Merge that branch first, or bring the tools over with the first card.
- **No game design questions.** These are pure speed fixes with unchanged output.
