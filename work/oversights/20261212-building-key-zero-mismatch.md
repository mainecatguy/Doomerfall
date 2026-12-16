# The two games use different numbers for one building in each town

Priority: low
Feature: Towns and building interiors
Summary: for the owner to read: still true, but no effect on play was found. Checked 2026-12-14.

**Answer:** it's still true, but nothing was found that a player would notice. The one thing it did break, that building's door lock, is fixed.

**What it is:** at most one building per town, the first one in the town's top-left corner. Doom calls it 0 and Daggerfall calls it 16777216. The only one we've seen is a
home in the test town. Nobody has counted how many towns have one, or what kind of building it usually is.

**What was checked:**
- Door lock: fixed, and the fix is still there.
- Corpses, drops and changes in the building: both games save and look these up under Doom's number, so they agree.
- Items the player drops inside: Daggerfall saves and finds these under its own number, so they agree too.
- Shops and stock, the people inside, quests, loot, owned houses and saves: these only ever use Daggerfall's number.

**Suggestion:** close it. A small tidy-up could make both games use one number, but nothing needs it today.

**Evidence:** `MakeBuildingKey` in `BuildingDirectory.cs`; `DoomerfallBuildingLocks.cs` (`Check`); `DoomerfallLocations.cs` (`OnEvent`, `Accept`, `SendPlace`);
`DoomerfallPiles.cs`; `UZDoom/src/playsim/dd_treadmill.cpp`. From reading the code, about 80 percent sure; nothing was run, and the quest code wasn't read in full.
