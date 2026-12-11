# Product Owner to Manager: handoff outbox

Owner answers the Product Owner heard that affect cards the Manager holds (in todo, partly blocked, or in flight).
Append one line per item. Send the batch to the Manager when it reaches 15 items or about every two hours, whichever
comes first, then move the sent lines under "Sent" with the date (owner, 2026-11-27).

Line format: `- <sheet item or decision file> answered: <card> can continue (<one-line answer>)`

## Pending

- New in todo: skillperks 10, Rifles perks (owner approved 2026-11-28, normal priority).
- Owner (2026-12-10): agents must report a known broken state they leave behind, not only note it in a code comment. Example: the agent that built Doom's close key for Daggerfall windows left a comment (`DoomerfallSkillXp.cs:62-65`) that a level-up sheet can close with points unspent, and never reported it; it became the critical `levelup` 02. Probably already a rule: check that it is, and that it reaches worker agents.
- Suspected oversights now carded (2026-12-10), remove from `suspectedoversights.md`: monster-drop piles vanish → `droppiles` 01 (critical); Doom item lost after load, net command misparse after long save, loading pause releases after 60 s, load during Recall, WorldLoaded skipped after load → `levelup` 03 audit (critical); graveyard dungeons with no entrance → `graveyards` 01. Town cache version key is already backlog (`backlog/town-cache-version-key.md`).
- More oversights carded (2026-12-10), remove from `suspectedoversights.md`: shop GunSet after load, Doom does not lock building doors, Civil War kills quest target, outdoor NPC use fails → `oversightfix` 01-04. Recheck of the rest: `work/notes/20261210-oversights-recheck.md` (2 stale, 1 covered).
- More oversights carded (2026-12-10), remove from `suspectedoversights.md`: fast travel outlasts 30 s → `oversightfix` 05 (medium); loop WIP commit sweeps untracked files → `oversightfix` 06 (critical). Guard bots trigger action records struck by the owner (archived). Joined town maps is stale: the owner confirms towns and dungeons are seamed into separate maps (archived).
## Sent

### 2026-11-28

- Sheet 47 answered: overnight lanes may build UZDoom into their own folder or reuse a recent lane's build ("Sure I guess. Why not?"). Sheet 63: lanes should have their own builds, and the note taker should clean up and delete builds after verification. Sheet 68: "yeah okay we may go to 3 lanes".

- Sheet 65 (parallel perk lanes claim the same character sheet slots): owner says it is a merge problem, so yours to handle at merge, not a question for them ("seems like a merge problem this is the wrong place for this question").
- Sheet 77-78 answered (new card luckdrops 01 in todo): Luck's extra ammo follows the dungeon pickup ammo mix (30/25/10/3); guard kills roll Luck drops too.
- Sheet 86 answered (burn, skillperks 07/08): keep the 0.2 s burn flinch.
- Sheet 32 answered (favourite stand-ins): expensive favourite spikes stay.
- Sheet 67 and 69 (owner leaning yes, to confirm): harness fixes for you: tests reject blank or wrong-size screenshots; perk tests run with god mode or high HP; check the 3 silent UZDoom exits.

- New in todo (owner approved 2026-11-28): hud 01 (HIGH priority, "hud is high priority btw"), drlafatigue 01, hud 02 (lower priority; owner approves its mockup before merge). The owner's mockups work/notes/20261128-hud-mockup*.png are committed on integration.

