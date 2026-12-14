# Crash when loading a save made near guards (2026-12-14)

## Cause

Palace guards, Orsinium orcs, Scourg Barrow residents and the city watch are UZDoom bots (`dd_guards.cpp`), so a save
holds them as extra players. A load keeps only the real player and destroys the other pawns (`ReadMultiplePlayers`).
That calls `WorldThingDestroyed` on the event handlers just read from the save, but their `owner` was only set at the
end of `FLevelLocals::Serialize`. `EventManager::SetupWorldEvent` read through the null owner: C0000005.

It needs more than one saved player and a handler with `WorldThingDestroyed`. Our mod got one on 2026-11-27 (2432182c, now
`ProjectileTag.zs`). Of the 18 main quest saves, exactly the 9 that crashed hold more than one player.

## Fix (`UZDoom/src/p_saveg.cpp`)

- `SetOwnerForHandlers()` moved up to right after the handlers are read.
- A saved bot is destroyed with its unused player. Otherwise it stayed, and a later guard in that slot would get two
  bots. Found by reading; the double bot itself was not reproduced.

The save format is unchanged, so existing saves load.

## Normal saves were at risk

Castle Daggerfall was entered by its door in a plain session (no main quest setup), and `save` typed inside. The unfixed
engine crashes loading that save at the same address (+0x581BE1); the fixed one loads it. The autosave made on entry
loads in both: it is written at map time 1, before the guards have spawned.

City watch in a town is saved the same way (older autosaves hold 2 to 5 players). Not tested: the one tried,
`outdoor-guards/auto03.zds`, stops with "Savegame is from a different level" on both engines, because the town map changed.

## Tests

| Test | Result |
|---|---|
| The 9 crashing saves, fixed engine | All load and keep running, no crash or VM abort |
| The 9 that loaded before | All still load |
| New saves in Scourg Barrow (mq04, 4 players) and Castle Sentinel (mq21, 9 players), then loaded | Both load; saved again, they hold 1 player and 0 bots |
| Stock DOOM.WAD E1M1: start, save, load; again with a bot added | Works |

`replay.py --break mq05`, fixed engine: passed 2 of 5 full runs (exit 0), the last two. mq05 failed once, while my own
other games were running; the broken copy failed as it should every time. mq10 failed in the other three full runs, with
other agents' builds and games loading the machine.
mq10 is unreliable without this change too: run alone in turn, the unfixed engine passed 1 of 3 and the fixed one 2 of 3,
and a full run on the unfixed engine also failed mq10. So the failures are not put down to this fix, but the replay
cannot be trusted on a busy machine.

## Not verified

- A save with city watch present.
- Play beyond about 10 seconds after a load, apart from the replays.

## Seen, not changed

Passive guards do not come back after a load: Castle Sentinel (mq21) and Castle Daggerfall have 0 guards after loading.
`DD_QueuePassiveGuard` runs only from `SpawnEncounters`, with leaders collected by `DD_MonstersEnterDungeon`, which a
restored map does not go through. So saving and loading empties a castle of guards. Re-entering was not tested.
