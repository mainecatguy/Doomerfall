# Two cases the gun picture cache does not catch by itself

Priority: low
Feature: Gun materials
From: notes/20261214-131425.md

- **A change outside the gun drawing code can leave old pictures in use.** If UZDoom's picture reading (`ReadBitmap`) or the way the DRLA PK3s are read changes,
  saved gun pictures are not thrown away unless someone raises "picture reading 1" in `MethodVersion` (`UZDoom/src/dd_tint_core.cpp`) by hand. Changed sprites are caught.
- **A saved entry that passes its damage check but still can't be read** (`ReadPrep`) shows that firing frame empty until the gun is drawn again. Only a bug in the code
  that writes it could cause this; disk damage is caught.

From the run's own notes. Confidence: high.
