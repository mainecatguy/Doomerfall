# Convert Daggerfall Save (low priority)

Priority: low
Feature: Convert a Daggerfall save
Section: Late development polish
Summary: Menu entry that loads a plain Daggerfall save, with a pistol and ammo. Low priority.

Waiting on: the owner; blocked as low priority.

Owner (2026-11-27): a "Convert Daggerfall Save" menu entry. It only loads the Daggerfall save without a Doom save; it is
not truly a conversion, but to the player it is and must be explained that way. Conversion comes "for free" since a
plain load already works (today only through `dd_load_daggerfall` at Doom's title). Make sure the player can use their
first weapon, and give them a pistol and some ammo. Also useful for testing.


Open details (2026-12-04, ask when scheduled): should every unhotkeyed Doom gun get its slot key on a plain load, only the drawn gun, or as now; and should a plain load ask for a Doom difficulty or use a fixed one.
