# Saves are tied to the outdoor map shape (grid or exact)

Priority: unknown
Feature: unknown
Closed: 2026-12-14, Settled: old saves are not supported before release, gamedesign/decisions/20261202-no-old-save-compat-owner.md.

Source: `20261204-053642-r3-mapshape` (card `02.opus.wire-exact-exteriors.md`). Unverified.

**What is wrong:** nothing records or handles which map shape a save used. `UZDoom/src/p_saveg.cpp:915-930` raises I_Error "Savegame is from a different level" when the map checksum or the line, side or sector counts differ. `UZDoom/src/playsim/dd_towncache.cpp:108` picks a grid or exact map for the same map name (such as DDT07154) from `DD_EXACT_SHAPE` alone.

**Evidence:** code reading. Load tests used fresh saves made with the switch on, so no cross-shape load was tried. No Doomerfall-specific recovery path was found or ruled out.

**Could break:** an outdoor save made with the switch off would probably fail to load with it on, and the reverse. This includes switching between `play.bat` and `play-grid.bat` if they share saves, making exact the default later, and any later converter change to exact geometry.

**Confidence:** medium-high.

**Related:** `20261203-saves-break-on-converter-change.md` covers converter changes; the grid/exact switch is the new part. `gamedesign/decisions/20261202-no-old-save-compat-owner.md` says old-save compatibility is not needed before release.
