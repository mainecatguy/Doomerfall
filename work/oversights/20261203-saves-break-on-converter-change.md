# Saves made inside a place stop loading once the converter changes

Source: 20261203-193341-r2-loadfreeze, 20261203-193341-r3-loadfreeze

**What is wrong:** a save made inside a place fails to load after the map converter changes ("Savegame is from a different level" / "Load failed: Doom could not restore its half").

**Evidence:** the 11-28 saves fail on batch25 but load in review/quest-foes, which still has the 11-27 converter. run_interior_load.py's built-in saves therefore fail on current builds. Already recorded as F2 in work/notes/20261124-105104-location-state-research.md and item 7 of work/backlog/location-record.md.

**What it could break:** players' saves across updates. Note: gamedesign/decisions/20261202-no-old-save-compat-owner.md says old-save compatibility is not needed before release.

**Confidence:** high.
