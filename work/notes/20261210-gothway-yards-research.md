# Gothway Garden "closed yards": research (Sonnet, read-only, 2026-12-10)

- The two "yards" are one walled cemetery: block (1,1) is GRVEAM34.RMB, a graveyard block. Its 13 "buildings"
  (keys 65792-65804) are cemetery wall pieces: BuildingType House5, no door record, no interior. Walls 1.8 m high.
- In the real geometry the cemetery is open: 96-unit (2.4 m) gates in the north, south and west walls, and a 224-unit
  opening in the north wall. The cached Doom map (exact-shape walls as raised sectors, 52-54 units) has the same gaps;
  a flood fill of the mesh shows one walkable area.
- The pockets exist only in Daggerfall Unity's CityNavigation grid (AutoMapData != 0 is blocked). The automap paints
  each wall as a 3-cell band with no gaps at the gates, plus a large blocked diamond around the monument.
- Every one of the 53 failed walks has a wall piece at one end: townspeople get homes and haunts in the door-less
  wall pieces (all 13 House5 sites in the town are wall pieces; about 8% of homes).
- Graveyard blocks of town size appear in 605 of 3,444 multi-block locations (84 block variants, all with door-less
  House5 walls); 506 have an enclosed grid pocket of 20+ cells.
- Not determined: which of the 81 people use each piece (only 12 logged); what automap value 250 means; whether the
  player can jump onto the 54-unit walls; the exact number of affected towns.
- Proposed: (A, leaning) never use a door-less site as a home, workplace or haunt (17 door-less places in town: the 13
  walls plus 4 others to check). (B, optional) build blocked cells from real model footprints, or cut the gate gaps,
  so people can walk through cemeteries.
- Scratch scripts: C:\Users\Patrick\AppData\Local\Temp\claude\s\299702102122\scratchpad (dfdata.py, geo.py, ascii2.py, flood.py).
