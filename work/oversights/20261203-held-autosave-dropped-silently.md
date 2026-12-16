# An autosave is skipped if the game can't save when it's due

Priority: low
Feature: Saving and loading
Summary: no old save is lost and the player is told, but that autosave is never made. Rewritten 2026-12-14.

**For the player:** sometimes a new autosave isn't made. They see "Autosave skipped: the game was not ready to save." No older save is touched. If they
then die or crash, they go back to an older save.

**What "dropped" meant:** both games have to save together. If Daggerfall isn't ready when an autosave is due, Doom remembers the request and keeps trying.
"Dropped" means it gives up and forgets the request.

**When it happens:**
- On entering a new place: if a Daggerfall window is open, or a new game is still starting. This is the more likely one.
- At any other time: only if Daggerfall isn't ready for 60 seconds in a row, such as when a window is left open. Moving by quest doesn't count toward it.
- Nothing tries again afterward. The next autosave is at the next change of map.

The first report said the player isn't told. That was fixed on 2026-12-03 (except when they're dead, when no message shows).

**Evidence** (`UZDoom/src/dd_bridge.cpp`): `DD_BridgeAutosaveHold`, the 60-second limit and give-up in `PumpSave`, the new place case in `PumpArrival`;
`work/notes/20261203-231855.md`. From reading the code; not run. Confidence high.
