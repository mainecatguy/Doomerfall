# Hot path and save audit (2026-12-05)

Read-only audit. No code changed, nothing built or launched. About 60 tool calls, so Part 1 is a targeted read, not a full sweep.
"Measured" means counted from the owner's files in `D:\dev\DoomDaggerfall-loop\play\run`. "Estimated" means worked out from code or extrapolated.
Not repeated here: the net-event overflow card (22.opus) and everything in `work/notes/20261205-bridge-load-audit.md`
(that note already covers the monster list resent whole on every death, `DoomerfallMonsters.cs:754-787`).

## Where the owner's save lives (Part 2 setup)

- The owner's run saves are UZDoom `.zds` zip files in `play\run\saves\` (100 files, 39 MB, newest 2026-12-05 22:59). **Daggerfall's save is embedded in each `.zds`** under `doomerfall/daggerfall/` (SaveData.txt, Doomerfall*.json and the rest). `play\dfu\PortableAppdata\Saves` is empty; nothing there to read.
- The only stand-alone Daggerfall saves are old ones in `C:\Users\Patrick\AppData\LocalLow\Daggerfall Workshop\Daggerfall Unity\Saves` (SAVE0 to SAVE2, newest 2026-11-27). They are plain Daggerfall saves with no Doomerfall data, so I did not use them.
- I measured two saves: **save41.zds** (2026-11-28, the heaviest of the ~4.5 hour playthrough on Nov 28: launcher started 17:34, save46 at 21:58) and **00004c48deadcb70-auto02.zds** (newest, a fresh game, so small). Playtime is my estimate from timestamps, not a counter.

## Ranked findings

### 1. Doomerfall's own saved data only grows, and each entry is heavy (measured, then extrapolated)

What is wrong: the ledgers are never pruned during a game. Everything below is raw JSON from save41, which is 12.1 MB raw in all and 0.8 MB zipped.

| Data | Where | Measured in save41 (~4.5 h) | Per entry |
|---|---|---|---|
| Pile ledger `DoomerfallItems.json` | `DoomerfallPiles.cs`, `DoomerfallLocations.cs` | 658 KB raw, 136 piles (14 empty, still kept), 78 `stocked` rows | about 5.3 KB per pile; the biggest piles are 21 to 25 KB (30+ items each) |
| Death ledger `DoomerfallMonsters.json` | `DoomerfallMonsters.cs:863,1012` | 328 KB raw, 120 deaths, 78 of them carrying a drop | about 2.7 KB average, up to 11 KB each (serialized items) |
| Place records `DoomerfallLocations.json` | `DoomerfallLocations.cs:519` | 264 KB raw, 45 places (10 dungeons = 234 KB, 30 buildings = 25 KB, 5 chunks = 7 KB) | one dungeon record was 135 KB (2636 mooks, about 51 bytes each); typical dungeon 20 to 30 KB |
| Daggerfall `sceneCache` in SaveData.txt | vanilla Daggerfall Unity | 633 KB compact JSON, 30 scenes in save41, 35 in save46 | about 21 KB per visited dungeon or building |
| Daggerfall `lootContainers` | vanilla | 91 KB, 12 containers | about 7.5 KB each |

Why it matters: these are rewritten and re-parsed on the main thread at every save and autosave (map-change autosave currently freezes the game 210 to 256 ms, `uz.log` lines "save 3/4/5", measured). Nothing in the ledgers ever shrinks: empty piles stay as keys, a death whose drop was already taken stays with its full item JSON, and a cleared dungeon keeps its whole record.

Estimate for 100 hours (about 22x the 4.5 hour run, assuming the same rate, which is a rough guess because a play-testing run is not a normal run): Doomerfall's three files go from 1.25 MB to about 28 MB raw. The vanilla `sceneCache` goes from 0.63 MB to about 14 MB raw (about 800 scenes if it is not capped; save46 had 35 so it is not capped at 30). That is roughly 40 MB of JSON parsed on load and written on each save, a freeze of seconds, not 250 ms. Zipped it stays near 2 to 4 MB, so disk is fine; the cost is load and save time and memory. I did not measure parse time. The estimate is uncertain by a factor of 2 to 3 either way.

Fix idea: when a pile is emptied or a death's drop is taken, store only the id (drop the item JSON and the empty pile key); consider reducing the record of a fully cleared dungeon to a "cleared" flag; check whether `sceneCache` needs old entries.

### 2. Log files are append-only with no rotation or limit (measured)

Where: `DoomerfallBridge.cs:114` opens the log with `new StreamWriter(path, true, ...) { AutoFlush = true }`, so it appends forever and flushes on every line. The launcher always passes `-dfbridgelog run\df.log` (`play\run\launcher.log`, measured).

Measured: `df.log` is 75.5 MB and 304,415 lines after three sessions (three timestamp restarts); `uz.log` is 30.3 MB. The steady load is periodic lines: `syncstat` (54,861 lines), `frame= heartbeat` (53,260), `sync engaged` (53,011), `latency rtt` (about 54,000). Over the newest 1129 s window the rate was 5,680 lines and 1.35 MB, which is **about 4.3 MB per hour** for `df.log` alone.

Why it matters: 100 hours is about 430 MB for `df.log` plus whatever `uz.log` adds (not measured), with one write call per line on the game's main thread. This is the one growth item that is certain, not a guess.

Fix idea: start a fresh log per launch (or rotate at, say, 20 MB), and log the periodic stats lines once per 10 to 30 seconds or only at change.

### 3. The look label does three full scans of every actor on every tic (code read, not measured)

Where: `dd_look.cpp:184` `DD_LookFrame` runs once per tic from `DD_BridgeFrame`. Its `Label()` calls `ItemInView` (`dd_items.cpp:207`, a full `TThinkerIterator<AActor>` plus `P_CheckSight` per candidate that outscores the best), `ContainerOnRay` (`dd_items.cpp:142`, a second full scan) and `DD_InfoLookPick` -> `Pick` (`dd_info.cpp:168`, a third full scan, with `IsNpc`/`IsTownsperson`/`RayHit` per actor).

Why it matters: cost scales with the total actor count, which includes corpses, gibs and puffs, not just monsters. With a slaughter-sized pack of a few thousand mooks, that is a few tens of thousands of actor visits per tic, 35 times a second, spent on a label that rarely changes. I estimate under 1 ms per tic at 8,000 actors on this machine, so this is a scaling problem more than a current one. Not measured.

Fix idea: look only every 4 to 5 tics (the label is shown, not aimed with), or keep a short list of piles, containers and NPCs instead of walking all actors.

### 4. Two 4 Hz polls walk the whole dungeon hierarchy and allocate per pile (code read, not measured)

Where: `DoomerfallItems.Update` (`DoomerfallItems.cs:120`, poll 0.25 s) calls `space.GetComponentsInChildren(true, found)` at line 198 and then, for every pile each poll, builds a string key (`place + "|" + id.ToString("x16")`, line 225) and calls `GetComponent<DaggerfallBillboard>()`. `DoomerfallPiles.Update` (`DoomerfallPiles.cs:65,113,128`, also 0.25 s) does a second `GetComponentsInChildren<DaggerfallLoot>(true)` over the same space and allocates a new `List<PileData>` each poll. Both run even when nothing changed (the hash is only checked after the scan).

Why it matters: a dungeon hierarchy holds thousands of GameObjects, so that is 8 or more full-hierarchy scans a second plus a string per pile per poll, forever while inside. Estimated 0.2 to 1 ms per scan, plus steady GC garbage. Not measured; the existing `DoomerfallWorldCost` tool could measure it.

Fix idea: cache the pile list per space and refresh it on a space change or when a loot object is created or destroyed; build the key string once per pile when it is first known.

### 5. The in-memory death ledger is never pruned and is scanned twice per poll (code read)

Where: `DoomerfallMonsters.cs:742` (`CollectRows`) and `:903` (`ShowDrops`) both loop over all of `ledger.deaths` every 0.25 s, and `ShowDrops` runs `Convert.ToUInt64(entry.Key, 16)` and `InPlace()` for every death in the place. `OnDeath` (`:863`) adds every follower death, and the "followers left to the location record" filter is applied only to the copy written for a save (`WriteLedger`, `:980-989`), not to the live ledger. So after clearing a slaughter dungeon the live ledger holds all its deaths until the next load.

Why it matters: this is small now (15 to 120 deaths), but after one cleared 2600-mook dungeon it is thousands of entries scanned 4 times a second, all game long, including in other places. Estimated well under 1 ms per poll, so low priority until finding 1 grows the ledger. It is also the engine behind the O(n squared) resend already noted in the bridge audit.

Fix idea: when a place is left, move its follower deaths out of the live ledger (the record already keeps them).

### 6. Possible spike: claim matching is quadratic (code read, low confidence)

Where: `dd_monsters.cpp:270` `RunClaims` builds a `free` list of every unclaimed monster, then each claim scans all of it. Claims are pushed for any spawned thing that is neither a monster nor a recognised DRLA spawner (`:331`) and live up to 35 tics (`ClaimTics`).

Why it matters: if a mod's replacement class slips past `DD_IsDrlaSpawner`, a 2600-mook dungeon makes 2600 claims against up to 2600 free monsters, about 7 million distance checks per tic for up to 35 tics. I did not find such a case; the normal path claims by spawner id. Treat as a risk to test with a non-DRLA mod roster, not a known problem.

Fix idea: bucket `free` by a coarse grid, or claim each id when its replacement is spawned (`DD_SpawnerHandoff`).

## Checked and judged fine (not problems)

- ZScript WorldTick/Tick handlers I read (Magic `LoseChasers` runs every 8 tics only while hidden; CivilWar and LocalWar tick on a 4 and 35 tic timer; Shots, Burn, DamageNumbers, Energy) are bounded. DamageNumbers caps itself at `MaxNumbers`; Burn drops records when the victim dies; the shot tags are cleared on world load and unload. `CarryPool` and the pistol fragment lock-on scan all actors, but only per shot.
- UZDoom statics in `dd_*.cpp` are cleared on place change (`reported`, `plans`, `leaderHealth`, `labels`, `guns`) or have their own caps (`blendCache` 64, `tileCache` 16, `natureCache` 16). `itemSpots` (`playsim/dd_treadmill.cpp:2301,2314`) is never trimmed, but it is per session and small (one vector per map item seen).
- Unity Updates in `DoomerfallAmmo`, `DoomerfallTownspeople`, `DoomerfallHotkeys`, `DoomerfallDoomItems`, `DoomerfallLocations` (sends a bounded share per frame, `PacePerFrame`), `DoomerfallBridge` (drain is event-driven) are timer-gated or cheap. `DoomerfallAmmo.Update` allocates a closure per ammo track per frame (`t.pending.RemoveAll(p => ...)`), which is minor GC churn only.
- `DiscoveryData.txt` is 554 KB raw (2018 entries) in the Doomerfall saves versus 6.6 KB in a plain Daggerfall save. The cause is `-dfdevtravel`, which marks half of all dungeons discovered at New Game (`df.log`: "2017 newly discovered"). It is a dev flag, not a leak. If that flag ever reaches players, the cost is 0.5 MB once, not growth.
- The UZDoom half of a save (`ddshat3e.map.json`, 6.9 MB raw, 441 KB zipped; newest 5.1 MB raw, 239 KB zipped) is mostly `objects` (about 6,000 to 6,900 objects at about 770 to 870 bytes each). It scales with how many actors the current map holds, not with playtime, so a slaughter map with several times more actors would be several times larger. Not a leak.
- The saves folder holds 100 `.zds` files (39 MB, largest 804 KB) because each game id leaves a newgame save and four autosaves. Autosaves rotate (4 slots); manual saves are the player's choice. Fine.

## What I did not get to

- No timing or memory measurements; no profiler run. All "cost" figures in findings 3 to 6 are estimates from reading code.
- Did not read: `dd_townsfolk.cpp` and `dd_npcs.cpp` ticks in detail, `dd_guards.cpp:261,337` scans, `dd_findnpc.cpp:195`, `dd_calm.cpp` beyond the tick, `dd_weather.cpp`, `dd_lights.cpp`, `dd_towncache.cpp` polling, the launcher, `DoomerfallQuestStandIns.cs`, `DoomerfallHiddenWorld.cs`, `DoomerfallWindow.cs`, `DoomerfallWorldLook.cs`, and the vendored-engine hooks (`DD_` calls outside `dd_*`, `Doomerfall` calls in Daggerfall Unity files).
- ZScript: read only the files with `ThinkerIterator` or `BlockThingsIterator`, plus Magic, CivilWar, LocalWar, Shots, Energy, Burn and DamageNumbers. Did not check per-tic work in Rifles, Shotguns, Automatics, Climb, Jump, Swim or WeaponMods, nor actors spawned in large numbers by guns (projectile trails, light actors).
- Did not check whether `uz.log` has the same append behaviour as `df.log` (assumed from its size, 30 MB).
- 100-hour figures assume the Nov 28 play-test rate holds, which is an unvalidated guess; I had no playtime counter, only timestamps.

## Daggerfall save contents (follow-up, 2026-12-05)

Measured from `save41.zds` (about 4.5 h in, Nov 28), `save46.zds` (end of that session) and `00004c48deadcb70-auto02.zds` (newest, a fresh game, so it shows the start-of-game baseline). All sizes below are **compact JSON bytes** (no whitespace). The files in the zip are indented, which is why `SaveData.txt` shows 2.1 MB there but 728 KB compact; the zip squeezes the whitespace out, so compact is the real information. Code: `SaveLoadManager.cs:927,1068` (save and load of `sceneCache`) and `SerializableStateManager.cs:66-200` (the cache itself). 100-hour figures are my extrapolation from 4.5 h and are rough (factor of 2 or 3).

### SaveData.txt top-level sections

| Section | save41 | save46 | auto02 (new game) | Grows with | Trimmed by anything? |
|---|---|---|---|---|---|
| `sceneCache` | 574 KB, 30 scenes | 602 KB, 35 scenes | 0.05 KB | places (buildings) visited | Only when you re-enter that exact building (`RestoreCachedScene` deletes the entry, `SerializableStateManager.cs:113`) or on a new game |
| `lootContainers` (the scene you are in) | 82 KB, 12 | 0 | 16 KB | nothing; current scene only | rewritten each save |
| `playerData` | 70 KB | 63 KB | 68 KB | inventory only (`regionData` 34 KB is a fixed 62-region table) | n/a |
| `enemyData` | 2 B | 2 B | 2 B | nothing: Daggerfall's enemies are not instanced (3D world off) | n/a |
| everything else (`header`, `dateAndTime`, `bankAccounts`, `travelMapData`, ...) | under 1 KB | | | nothing | n/a |

### Ranked: the biggest real growth first

**1. `sceneCache`: 93% shop shelves, and 90% of that duplicates Doomerfall's own ledger. Trim (measured, estimated at 100 h).**
- What it is: each interior you leave is cached as its loot containers and action doors (`CacheScene`, `SerializableStateManager.cs:82-97`; callers `PlayerEnterExit.cs:688,861`, `Teleport.cs:149,151`). All 35 entries in save46 are `DaggerfallInterior` scenes, none are dungeons or the exterior.
- Contents in save41: 80 containers, 570 KB; 67 are `ShopShelves` (535 KB, about 8 KB each, some 25 KB), 11 `HouseContainers` (18 KB), 2 `DroppedLoot` (18 KB). Each stocked item is a full item record (about 700 bytes of JSON).
- Duplicate: `DoomerfallItems.json` `piles` holds the same shelves under `B<map>:<building>|<id>` keys (78 of 136 piles are building keys, 515 KB for the buildings in the scene cache). `DoomerfallItems.ApplyLedger` (`DoomerfallItems.cs:291-303`) clears the container and loads the ledger's items over whatever Daggerfall restored, and `RecordShelf` (`:444-455`) writes shelf state into the ledger for restock, sale, save and load ("the Doom item ledger owns shelf state across re-entry, save, and load", `DoomerfallShopLedger.cs:50`). So when a ledger key exists, the scene-cache copy is overwritten and never used. I matched 78 of the 80 cached containers to ledger keys; the 2 others I did not identify.
- Growth: 30 to 35 scenes in about 4.5 h is 7 to 8 buildings an hour, about 17 KB each. At 100 h: about 780 scenes, **about 13 MB compact in the scene cache plus about 11 MB in the ledger copy**. Nothing removes an entry for a building you never re-enter.
- Verdict: **trim**. Drop a cached container's items when the Doomerfall ledger has a key for it (or skip caching shop shelves and house containers in a bridge session). Keep the container's presence only if something needs it; I did not check that. What breaks if wrong: a shelf with no ledger key would be re-rolled by Daggerfall's restock on entry, so a player's sold-back item could vanish. Not verified: whether every shelf always gets a ledger key before its scene is cached (78 of 80 here), and whether `RestoreLootContainerData` needs the entry to exist to match by `loadID`.

**2. `AutomapData.txt`: grows per location visited, never trimmed. Keep, low priority (measured).**
- 108 KB compact in save41 (5 locations), 68 KB in save46 (5), 55 KB in auto02 (2). It is one entry per dungeon or town ever visited, `blocks` is almost all of it: about 7 KB for a small crypt to 40 KB for a large dungeon, about 21 KB average. Towns visited from outside are tiny (0.4 to 0.6 KB).
- Written and read by DFU's automap (`SaveLoadManager`'s `AutomapData` file). Doomerfall needs it: `DoomerfallUi.cs:559-574` opens Daggerfall's own automap window as the map UI.
- At 100 h: assuming about 1 new dungeon an hour, about 110 locations, **about 2.3 MB compact**. Small. Only worth trimming if it ever shows up in a profile.

**3. `DiscoveryData.txt`: the size you saw is the dev flag, real growth is tiny. Keep (measured).**
- 330 KB compact (589 KB file) in save41 with 2023 entries, 331 KB in save46 (2025), 314 KB at the start of a new game (2018). Growth from 2018 to 2025 over 4.5 h is 7 entries. The 2017 starting entries come from `-dfdevtravel`. `discoveredBuildings` is filled for only 4 to 7 entries (13 to 15 KB).
- Each entry is about 160 bytes, so even a real game that discovers thousands of locations stays under 1 MB. At 100 h with the flag off: well under 100 KB. With the flag on: 0.33 MB constant plus about 2 KB.
- Verdict: keep. Dev-only baseline, not a leak.

**4. `QuestData.txt`: grows with quests taken. Keep (measured).**
- 64 KB compact in save41 (2 quests: 9 KB and 55 KB), 98 KB in save46 (3 quests), 139 KB in auto02 (4 quests, two of them the tutorial and a class quest). Per quest 9 to 55 KB, mostly the quest's own log and resource text.
- It is Daggerfall's quest state, which Daggerfall owns, and Doomerfall's quest stand-ins read it. Keep.
- At 100 h: depends on how many quests stay open. If completed quests stay saved, about 50 quests at 25 KB is about 1.3 MB; I did not check whether DFU drops finished quests. Not measured.

**5. `ConversationData.txt`: bounded, jumps around. Keep (measured).**
- 36 KB, 54 KB and 435 KB compact. The 435 KB at new game is `listRumorMill` (427 KB) which shrank to 33 KB in the later saves; I did not find why, but it did not grow with play. Bounded (DFU's rumor mill and talk topics), not playtime.

**6. `FactionData.txt`: constant. Keep (measured).**
- 177 KB compact in all three saves (366 factions). Same size at start and after 4.5 h, so no growth. It is the full faction table, and Daggerfall owns reputations and guild state. Zips to 23 KB.

**7. `playerData` and active-scene `lootContainers`: bounded. Keep (measured).**
- 63 to 70 KB and 0 to 82 KB. Grows only with the inventory (items 34 KB for 43 to 44 items, about 780 bytes each) and with the one dungeon you are standing in. The 12 `RandomTreasure` containers in save41 are the active dungeon's; Doomerfall's `DoomerfallItems`/`DoomerfallPiles` also record dungeon piles (58 `D` keys), so these may be partly redundant, but they are bounded to one scene, so not worth the risk.

### Totals at 100 hours (estimated)

- Daggerfall's part of a save, compact: today 0.73 MB (save41). At 100 h: scene cache about 13 MB, automap about 2.3 MB, quests up to about 1 MB, the rest about 0.8 MB: **about 17 MB compact, about 80% of it the scene cache**. Together with the Doomerfall ledgers from finding 1 above (about 28 MB), the scene-cache shelf duplication is the single biggest redundant piece: about 11 MB of the 28 MB plus the whole 13 MB.
- Trimming the scene-cache shelves alone would take the 100-hour total from about 45 MB compact to about 20 MB.

### What I did not get to

- Did not run any save or load with the scene cache trimmed, so "what breaks" is from reading `ApplyLedger`, `RecordShelf` and `RestoreCachedScene`, not from a test.
- Did not identify the 2 cached containers with no ledger key, did not check `RestoreLootContainerData` for a dependence on the cache entry existing, and did not read the action-door half of the cache (60 to 70 bytes in total, so negligible).
- Did not check whether DFU drops completed quests from `QuestData`, or why `ConversationData` shrank from 435 KB to 36 KB.
- Did not measure parse or write time for any of these; the 100-hour sizes assume the Nov 28 rate of about 7 buildings and 1 dungeon an hour, which was a test session and may not match normal play.
