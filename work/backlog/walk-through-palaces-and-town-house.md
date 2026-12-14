# Walk-through palace walls and one town house

Priority: unknown
Feature: Solid collision that matches Daggerfall
Section: Left over from finished cards
From: 01.opus.collision-against-daggerfall-meshes.md

The collision report found but did not fix these: Castle Daggerfall's and Castle Wayrest's palace walls have no blocking line at ground level, Castle Daggerfall's east and south wall walks have no top, and one L-shaped house model is walk-through in every town. Likely cause for the house model (traced, medium confidence): `ExactExterior.cs` `XUnreachedLayers` keeps the inside open when the reach flood gets in; the palace walls are probably the same. The wall-walk top at Castle Daggerfall has no known cause yet. Not established: whether Daggerfall lets the player through the doorway at Midbrugh Hollow (x 3216, y -2448 to -2352) or the converter leaves that door's face out of collision on purpose. Castle Wayrest also has two large walk-through buildings at 2494,-3841 and 526,-561 (`group9726-02.png`, `-03.png`). Castle walls also let the player stand 57 to 75 units under a sloped or low underside where Daggerfall's body touches the model, about 16 units further than Daggerfall (Castles Masterwing 7155, Mastering 18, Kingford 8246); likely cause: the sloped underside is flattened into one flat ceiling just above body height. Sentinel and the wilderness between places were not checked. Rerun `run_parity.py capitals towns` after a fix. Notes: work/notes/20261214-091338.md.

Order: do `town-cache-version-key.md` first, or clear the caches. Places already converted on a player's disk are not rebuilt, so this fix would not reach them.
