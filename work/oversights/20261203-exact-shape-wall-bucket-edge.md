# Exact-shape wall lookup misses walls on 64-unit bucket edges

Priority: unknown
Feature: unknown

What is wrong: `ExactShape.cs` `XWallSide` and `XBlockingWall` look up walls only in the 64-unit bucket of the sample point. A sample at x = 1151.9999 misses a wall at x = 1152.0 stored in the next bucket.

Evidence: on Gothworth Commons a house's west wall at x=1152 was invisible to the lookup until `XOpening` (`ExactExterior.cs`) searched every bucket within reach. The town headline then went from 0.143 to 0.053.

Could break: dungeon exact maps (hollow-solid, behind-wall and wall-in-open-air tests) wherever walls lie on multiples of 64, which block outlines often do: missed blocking walls or hollow pillars.

Confidence: medium (seen and fixed on the exterior path, not measured on dungeons). Left unchanged to avoid conflicts with dungeonshape 04.

Sources: 20261203-203933-r1-mapshape, r2, r3 (card 01.opus.exact-shape-all-map-types).
