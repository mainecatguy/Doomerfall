# Run 20261215-181455: Extraction Playtest, the dungeon start spot is clear of enemies (card extractionstart 01)

## Result

With the flag on, entering a dungeon by its door puts the player at the first of card 02's fixed spots that has no
living enemy within 10 feet (and still walks to the entrance, as card 02 checks). If none of the 256 spots tried is
clear, card 02's own spot is used: the enemies within 10 feet of it are killed, then the player is put there. Without
the flag nothing changes. Tested standalone on 5 dungeons and in the paired game (Privateer's Hold: card 02's first two
spots had monsters beside them; the third was clear and used).

## Plan (as run)

1. Find when the dungeon's monsters exist relative to card 02's move.
2. Wait for them, then try card 02's picks in order: the first that fits and is clear.
3. No clear pick: card 02's spot, kill within 10 ft, then drop.
4. Standalone test with test monsters (none / near / everywhere / flag off), paired test, E1M1. Demo.

## Findings that shaped the design

- **In the paired game the monsters arrive after card 02's move.** Card 02 moves the player on the map's first tic
  (maptime 0). With a bridge, `DD_MonstersEnterDungeon` (dd_monsters.cpp) only asks Daggerfall
  (`DD_SetupWait("monsters")`); the mooks are spawned when Daggerfall's list arrives, about 200-300 ms later. A check on
  the first tic would always see an empty dungeon. Without a bridge the stock roster spawns at once.
- **The playsim is frozen after the first tic until the setup gate is ready** (dd_bridge.cpp `DD_BridgeArrivalFrozen`,
  `PumpArrival`), and the arrival autosave is taken the moment the freeze ends, before any further tic runs.
- 10 feet = 3.048 m x 30 map units per metre (`DoomerfallRules.UnitsPerMetre`, Daggerfall's 40 per metre at 75%) = 91.4.
- The encounter planner keeps its "entry zone" (500 walking units from the entrance) free of the army; card 02's spot is
  outside it by design, which is why the player could land beside a pack.

## What changed

- `mods/doomerfall/src/zscript/DoomerfallExtractionStart.zs`
  - On a door entry (detected on the first tic as before) the handler holds the setup gate ("extraction start") and
    waits: at least 2 tics, then until every other system is ready (monsters, place record), at most 210 tics.
  - Picks: card 02's, same fixed order. "Clear": no living monster that is not friendly within 10 ft (across: from the
    spot to the monster's side; up/down: the gap between the two bodies). Found through the blockmap, plus a list of the
    rare monsters outside the blockmap. A Monster-flagged spawner counts (its monster appears where it stands).
  - No clear pick: the first pick that fits (card 02's spot). Enemies within 10 ft get `DamageMobj(null, null,
    TELEFRAG_DAMAGE, 'None', DMG_FORCED | DMG_THRUSTLESS)`; then the player is moved. For 35 tics after
    (dd_monsters.cpp ClaimTics, how long a spawner may take) a monster spawned after the drop within 10 ft is killed too.
  - Then the hold is released.
- `UZDoom/src/dd_setup.cpp`: `DD_SetupExtractionStart(op)` (hold / release / are the others ready) exposed as
  `Actor.DD_ExtractionStartSetup` (vmthunks_actors.cpp, actor.zs); `DD_SetupOnlyExtractionStartHolds()`. While the hold
  is present the gate does not time out (the hold itself ends within 210 game tics).
- `UZDoom/src/dd_bridge.cpp` `DD_BridgeArrivalFrozen`: one condition added: the arrival freeze ends when only the
  start's hold is left, so the handler's tics run; the arrival autosave still waits (`DD_SetupReady`) and the screen
  keeps the old frame until then (`DD_BridgeHoldFrame`), so the player never sees the entrance. Nothing changes unless
  the hold exists, which needs the flag, a converted dungeon and a door entry.

## Checks (all run)

- `tools/extraction_start/clear_check.py --out D:/dev/DoomDaggerfall-build/extractionstart01[b] --from
  D:/dev/DoomDaggerfall-build/extraction02 <dungeons>`: UZDoom (uzdoom-extractionstart) + mod + `clear_zscript.zs`, each
  through quiet_run with a private config. **5 of 5 PASS** (Privateer's Hold, #630439035, #6634853, #19021260, #728811286):
  - none: card 02's spot (same nodes as run 20261215-171109), walk to the entrance in the walk graph.
  - near (3 Zombiemen within 10 ft of that spot): a different spot, clear, nobody killed, walks out.
  - everywhere (8,567 to 14,379 Zombiemen, one within 60 units of every walk spot): "no clear spot among 256 picks",
    card 02's spot, 8 to 17 killed, **0 living within 10 ft on the arrival tic**, walks out.
  - off (flag off, monsters everywhere): entrance start, nobody killed.
  - In "everywhere", 2 to 11 test monsters are within 10 ft again at tic 45: they were spawned into each other and on
    floors below, and the engine pushed them up and sideways after the drop (their spawn points are logged). A test
    artifact; the check counts at arrival. Real monsters walking up later is combat.
  - Cost of the choice: 15-32 ms once per entry (logged), with 14k monsters in the map.
- `tools/extraction_start/clear_paired.py` (assemble + run, paired game, launcher `--extraction`, through quiet_run):
  **all 6 PASS** on the final build. Log (`review\extractionstart-01\run-checks\clear`):
  `DDENC spawned 90 mooks` then `DDEXTRACT start node 6218 ... pick 3` and `clear: ... 90 living enemies in the map, 2
  fitting picks had one; waited 2 tics`. Bridge log order: `monsters ready 310.8 ms`, `extraction start ready 332.3 ms`,
  `playsim frozen 14 tics ... until setup was done`, then `autosave for a map change` with the player at space
  752,848,256 = node 6218 (564,636,192) in Daggerfall units (/0.75).
- `tools/extraction_start/e1m1_check.py` with the final UZDoom: DOOM.WAD E1M1 stock and with the DRLA set: both PASS,
  handler idle, no errors.
- Builds: UZDoom `uzdoom-extractionstart`, bridge DLL `bridge-extractionstart`, launcher `launcher-extractionstart`,
  Daggerfall Unity from this worktree (`CliBuild result: Succeeded`; no Daggerfall source changed). The Unity build
  touched four Addressables asset files in the worktree; they are left uncommitted (build output).

## Failed approaches

1. First paired run: the arrival autosave was written on the gate's 5 s wall-clock timeout with the player still at the
   entrance, because the playsim was frozen waiting for the gate I was holding (deadlock until the timeout). Fixed by
   ending the freeze when only the start's hold is left, and exempting the hold from the timeout.
2. The paired build in `review\extraction-playtest` could not be reused: its Daggerfall Unity, bridge DLL and launcher
   use a bridge layout this branch does not produce (bridge error -5; DFU: `schema 77cb..., expected d496...`). Built all
   three from this worktree instead.
3. A ZScript field named `clear` clashed with the method `Clear` (names are case-insensitive); renamed `isClear`.

## Known gaps

- A killed monster is a real death: Daggerfall's world table records it, Doom drops its items, nobody gets credit or
  experience. A quest foe within 10 ft would be killed like any other (question raised).
- "Enemy" = any living monster not friendly. A passive guard bot in a dungeon would count and could be killed.
- The fallback has not been seen in the paired game (every dungeon tried had a clear pick); it is tested standalone.
- During the wait the player stands at the entrance for 1-2 tics while the screen still shows the loading frame.

## Play-test list (owner)

1. `D:\dev\DoomDaggerfall-loop\review\extractionstart-01\play.bat`, tick Extraction Playtest, New Game, enter the City of
   Daggerfall's dungeon: no monster beside you at the start; the entry still feels instant (a moment of loading frame).
2. Several dungeons: how often a pack is just beyond 10 feet (10 feet is small against a pack that wakes at once).
3. The autosave on entering: load it, you are at the moved spot.
