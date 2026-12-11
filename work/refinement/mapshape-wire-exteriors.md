

> Moved to `work/queue/mapshape/03.opus.exact-shape-by-default.md` (owner 2026-12-05: urgent).
Also (batch 29 merge agent, 2026-12-04): building interiors convert exact only with `DD_EXACT_SHAPE=1` (`CityExport.cs:81`). Batch 29 made exact the default for dungeons and removed `play-exact.bat`, so no launcher gives exact interiors any more. A small card could make interiors follow the new default (grid behind `DD_GRID_SHAPE=1`), with their paired building-load check.

## Update (manager, 2026-12-04): `mapshape` 02 verified (`agent/mapshape-20261204-053642`)

Exact exteriors now reach the game behind `DD_EXACT_SHAPE=1`, with their own cache files. Reviewer flags to settle before making them the default:
- Sliver seams in the exact writer (20 on Daggerfall city); the GL render-hack skip only applies with the switch on, so mesh view off on a large exact exterior can still crash. Suggested cause fix: weld near-equal vertices in `XWriteMap` (`ExactShape.cs`).
- No frame rate, load hitch or save cost measured on large exact towns (DDT09183: 59,377 sectors, 143,614 lines, 9,402 3D floor controls). Compare with the grid map.
- Each uncached outdoor conversion builds the grid map and then the exact map (about 4 s extra on Daggerfall city); the raster path stays a dependency.
