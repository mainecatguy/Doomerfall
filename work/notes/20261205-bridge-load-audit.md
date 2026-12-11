# Bridge load audit (2026-12-05)

Read-only code audit plus a count over the last paired run's logs (`D:\dev\DoomDaggerfall-loop\play\run\df.log` and `uz.log`, 2026-12-05). Nothing was run or built. "Measured" means counted from those logs. Everything else is estimated from code.

## Capacity (from code)

- Each direction holds 4096 ring slots plus a 16384-event outbox, 20480 events (1.3 MB) in all (`bridge/doomerfall_bridge.h:39-40`, `doomerfall_bridge.cpp:391-410,553-574`).
- The outbox is filled and flushed only inside `dfb_send` and `dfb_flush`. Daggerfall calls `dfb_flush` once per frame (`DoomerfallBridge.cs:698`). UZDoom calls it once per `DD_BridgeFrame` (`dd_bridge.cpp:3057`).
- `dfb_send` returns `DFB_ERR_OUTBOX_FULL` when both are full, and the event is gone. **Nothing acts on that.**
  - Daggerfall's `Send` and every `dfb_send` call there discard the result (`DoomerfallBridge.cs:156,370,394,433,696`).
  - In UZDoom only `HpSend` (`dd_bridge.cpp:1290`) and the skill XP relay (`dd_skillxp.cpp:32`) look at it, and neither raises a fault. The `OUTBOX_FULL` return value, the "bridge fault" in the header comment and the contract are never acted on anywhere.
  - Overflow therefore means silent loss of whichever events come after the point where it fills.
- Bulk slots are 64 KB.
  - The sheet is written only when it changes (`DoomerfallSheet.cs:114`). Faces and the HUD art are gated too.
  - Item art is capped to fit (`dd_items.cpp:454`).
  - I found no overflow risk there.
- Both sides drain without a limit each frame (`DoomerfallBridge.cs:423`, `dd_bridge.cpp:2985`). UZDoom's drain runs before `TryRunTics`, so it keeps running while Doom is paused (`d_main.cpp:1605`).

## 1. Worst realistic load

Measured baseline: 0 outbox use, `outbox=0` on every one of about 109,000 log lines. Place records: the biggest answer Daggerfall sent was 296 events (the exterior ledger, 15 chunks, 159 facts). The biggest record UZDoom sent back was 2636 facts. A normal dungeon record is about 60 to 90 events.

| Situation | Direction | Events (estimate unless marked) | Overflows? |
|---|---|---|---|
| Slaughter dungeon record, one fact per mook, on leaving or saving | UZ to DF | 2,636 measured, so about 169 KB. "Thousands" more is plausible. | No. UZDoom sends 2048 per frame, and only when its outbox is empty (`dd_locations.cpp:38,197-211`). |
| Load of a long game: Doom asks for every exterior chunk | DF to UZ | One event per fact, plus about 5 per chunk. Measured 296 for 15 chunks. A late game could reach tens of thousands. | Risk. See risk 2. |
| City walking, townsfolk list | DF to UZ | 2 + up to 128 rows + corpses, sent **every 0.5 s whether or not anything changed** (`DoomerfallTownspeople.cs:30,33,113-145,400-436`). About 260 events/s, 16 KB/s. | Not while Doom drains. The outbox lasts about 75 s if UZDoom stops. |
| Dungeon pile list | DF to UZ | begin + piles + boxes + end. Measured: 1953 lists, 21,045 piles in total, largest 38 piles. This is the case that crashed (bugfix-22). | The bridge copes. The Doom network event stream (14000 bytes per tic) is what broke. |
| Dungeon quest-foe list | DF to UZ | 5 + rows. Rows include one MONSTER_DEAD per ledger death in the place (`DoomerfallMonsters.cs:742-744`). Measured: 1982 lists, 104,415 rows in total, largest 240. | No. |
| Combat, many hits per tic | UZ to DF | One HP event per hit or heal (`dd_bridge.cpp:1279-1304`). Large packs with hitscan could produce dozens per second. | Ring and outbox are fine. HP events refused by a full outbox are lost hits (the `hp_flags`/applied counters notice, nothing resends). |
| Saving | Both | Handshake events plus the UZDoom place record. Small beyond the record. | No. |
| Menus, rest, fast travel (Daggerfall paused or busy) | | UZDoom keeps draining. Daggerfall's `Update` drains first thing (`DoomerfallUi.cs:293-295`) even while its clock is held. | No. A 4 fps Daggerfall (see `work/oversights/20261205-imgui-stalls-without-gui-events.md`) only delays drains by 250 ms. |
| UZDoom main thread blocked by a loading hold (big dungeon spawn) | DF to UZ | Daggerfall's polls run on `Time.unscaledTime`, so the loading pause does not stop them. In a city that is 260 events/s. | 20480 events last about 75 s. A long block in a town fills the ring and then drops events. |

Is the bridge drained while each side loads?
- UZDoom does not drain during a loading hold, because the hold blocks its main thread (the code comment at `DoomerfallBridge.cs:683` says so). It also does not publish state.
- Daggerfall keeps running `Update` and drains, except during the one or two long synchronous frames of a scene load.
- `DD_BridgeWaitSeason` (`dd_bridge.cpp:2952-2974`) drains into an unbounded `std::deque` for up to 20 s, which is fine.

## Ranked risks

1. **Silent loss on overflow, no fault path.** The result of `dfb_send` is ignored in Daggerfall and nearly everywhere in UZDoom (see Capacity).
   - Evidence: `DoomerfallBridge.cs:370`, `dd_bridge.cpp:218,267,499`, `dd_locations.cpp:205`, and 40-odd others.
   - Size: bounded by 20480 events, so the loss only happens in the rare cases below.
   - Fix idea: have `Send` count refusals and raise one visible fault, plus a resync request (every list kind already has a `*_REQUEST` event).
2. **Place records can lose facts and still be accepted.** UZDoom logs `arrived with N of M facts` for a short record but then uses it (`dd_locations.cpp:463-472`).
   - A short record means monsters that should be dead come back, or corpses and items vanish. This is permanent-state loss.
   - Trigger: a big ledger answer after a load while UZDoom is blocked or Daggerfall's drain stalls. Daggerfall posts 2048 events per frame regardless of how full the ring is (`DoomerfallLocations.cs:122-137`). At 60 fps that fills the 20480 capacity in about 10 frames if UZDoom does not drain.
   - Fix idea: ask `dfb_get_stats` for `ring_used_out` and `outbox_count` before posting, and treat a count mismatch at END as a failed record (ask again), not a short one.
3. **Network event path counts frames, not tics.** `MaxEventsPerFrame = 16` "keeps a long list from overflowing one tic's network buffer" (`dd_items.cpp:52,998-1007`; same constant in `dd_doors.cpp:32,133`).
   - A tic is 1/35 s, but a render frame is much shorter. At 300 fps a tic is about 8 frames, so 16 per frame is about 137 strings per tic. A pile string is about 130 bytes, so about 18 KB. That is over the 14000-byte limit.
   - While Doom is paused no tic runs, so nothing flushes and the buffer keeps growing. This is the bugfix-22 cause.
   - The `outgoing` and `doomOutgoing` deques also have no bound. The bugfix-22 card removes this for piles and doors. The cap logic itself should be per tic.
   - Fix idea: cap by `gametic` change, not by frame. Move everything left in `dd_items.cpp` that is not a pile (`dfa_*`, `dfg_*`, `dfd_*`) off string net events too.
4. **A full UZDoom block drops events.** See the last row of the table. Fix idea: gate Daggerfall's poll loops on UZDoom's phase (`peer.uzPhase == LOADING`), as `LoadRunning` does for its own loads.

## 2. Bloat, worst first (heavy realistic case)

1. **Townsfolk list resent whole every 0.5 s** (`DoomerfallTownspeople.cs:113-145,400-436`). Up to 130 events (8 KB) per publish, 16 KB/s, 4 events per frame at 30 fps, and every row is resent even when nobody moved. Rows carry position and velocity, so Doom could extrapolate. It is only skipped when nothing is listed (`listedEmpty`).
   - Fix idea: send rows only when the position differs from where Doom's extrapolation puts the person, or at 5-10 s resync intervals. Send the list as a whole only on entering the town.
2. **Pile list resent whole on any change** (`DoomerfallItems.cs:140-145`). The hash includes each pile's item count, so every item taken re-lists every pile.
   - Measured: 1953 lists for 21,045 piles in one session. The worst case is 38 piles per list, about 40 events (2.6 KB) each time. Doom converts each row to a 130-byte string (`dd_items.cpp:870`), so one take is about 5 KB of network event bytes.
   - Covered by the bugfix-22 card. Same pattern found elsewhere (below).
3. **Quest-foe list resent whole on any change** (`DoomerfallMonsters.cs:281-286,754-787`). It carries one MONSTER_DEAD row per death ever recorded for the place, and each new death changes the hash. Cost is O(deaths squared) over a dungeon visit.
   - Measured: largest list 240 rows. 1982 lists carried 104,415 rows, about 53 rows per list.
   - Also 3 ENCOUNTER_TEXT events plus an ENCOUNTER_AREA event, all the same strings each time.
   - Fix idea: send the dead ids and encounter text once per place visit (or when they change) and keep the list for new placements only.
4. **NPC list resent whole** (`DoomerfallNpcs.cs:225-277`) on change. Small in practice: indoor NPC counts are in the dozens. Same pattern.
5. **Place records are one event per fact** (`DoomerfallLocations.cs:459-468`). A fact is about 40 bytes but takes a 64-byte slot. About 2600 events (166 KB) was measured for one record. Packing two facts to an event would halve it. This is low value because the 2048-per-frame pacing already copes.
6. **Strings where ids would do:**
   - `dfa_loaded:<tier>:<type>:<comma-separated tags>` and the `dfg_*` gun class strings go through network events (`dd_items.cpp:932,916`).
   - Ammo and gun class names ride in each `dfb_doom_item` payload.
   - These are small and infrequent. They are not worth a change on their own.
7. **State sent as both state and events:** HP is an event per hit plus `hp_current` and `hp_applied_event` in state. This is deliberate (events are the ground truth, state is the confirmation), so it is not waste.

## 3. Robustness notes

- **Outbox full is not handled** (risk 1). `dfb_send` also increments `nextSeq` before checking, then rolls it back on refusal (`doomerfall_bridge.cpp:557,565`), so there is no gap to detect: the receiver never learns anything was lost.
- **Peer not draining, UZDoom side:** Daggerfall's pacing does not check peer state. Only UZDoom's `Pump` checks the outbox (`dd_locations.cpp:200`).
- **Frame equals tic assumptions:**
  - `MaxEventsPerFrame` (risk 3).
  - `Time.frameCount` is stamped into `ev.tic` on the Daggerfall side (`DoomerfallMonsters.cs:760` and others), though UZDoom stamps real tics. Anything comparing the two is not comparable; I did not find code that does.
  - HP events use a 4096-entry pending ring indexed by event number (`dd_bridge.cpp:1251,1296`). That is fine unless 4096 hits are unconfirmed at once.
- **Net events stall while Doom is paused.** Every `dd_*` use of `SendNetworkEvent` (`dd_items.cpp:1000,1005`, `dd_doors.cpp:135`, `dd_climb.cpp:44`, `dd_setup.cpp:43`) queues into a stream that only flushes on a tic. Only `dd_items` and `dd_doors` can grow with the area. `dd_climb` sends one string per sheet change. `dd_setup` sends one fixed event per level.
- **The other `dd_*` files you listed do not use `SendNetworkEvent` at all.** The grep found only the four files above.
  - `dd_skillxp.cpp`, `dd_fistfatigue.cpp` and the climb uses event in `dd_climb.cpp:55+` are the other direction: the mod sends a network event, C++ relays it to Daggerfall as a bridge event. They are bounded (about 1 per second per skill, 64 skills at most).
  - `dd_findnpc.cpp` and `dd_info.cpp` send bridge events one request at a time. I did not find a growing path. `dd_bridge.cpp` sends no area-sized lists.
- **Stale data:** every list carries a generation, and UZDoom discards events from older generations (`dd_monsters.cpp:1029`, `dd_locations.cpp:407-411`). That part is sound. The only gap is the one in risk 2.

## What I did not do

- No run, no build, no fault injection. The overflow numbers are arithmetic on the constants, not observed overflows. No overflow was seen in the logs I counted.
- I did not read every per-system `.cs` file. I covered items, monsters (dungeon and outdoor), NPCs, townsfolk, locations, sheet and the other bulk publishers, and HP.
- The town row count (128 maximum) is a code cap. I have no measured count for a real city.
