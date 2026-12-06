# Quests: what is still owed after the bare-bones pass

Keep this list until every line is done. The bare-bones pass is `questsbasic` 01-04 (01-04). The
detailed cards for the proper versions are in `work/queue/quests/proposed/`; reuse them when grooming.

| Still owed | Stand-in for now | Notes |
|---|---|---|
| A fixed close-match monster leader per Daggerfall enemy type (owner wants this) | Whatever leads a pack today | proposed card 1 |
| Calming that leaves the foe and pack in the world, passive until shot | Pack vanishes, if easy; else not done yet | proposed card 9; owner wanted a deep dive. Lean: whole pack calms |
| Outdoor monster packs: quest ambushes and outdoor random encounters | Done by `outdoorpacks` 01 (batch 22): planned packs near the player | random outdoor packs are dropped once left behind; `exteriorpacks-01` (refinement) brings them back |
| Player casting for named-spell quests | A hit or Use counts, if easy; else not done yet | needs `magic-casting-and-self-spells` |
| Foe teams, infighting, spells cast on foes | Ignored | proposed card 9 |
| Quest items riding moving dungeon pieces | Only reachable | proposed card 5 |
| ~~Rescue polish, follower faces checked~~ | Done by questsfull 1: C0B00Y03 played to reward, face on HUD (`work/notes/20261205-233006.md`) | proposed card 6 |
| ~~Talk and deliver cases questnpcs never ran~~ | Done by questsfull 1: home placement, place npc, create npc; F0B00Y00, A0C01Y09, A0C00Y16 to reward | proposed card 3 |
| Cure quests and how the diseases play | Sweep only | proposed card 10; `lycanthropy-and-vampirism` |
| Main quest: every step and dungeon mechanisms | Sweep only | proposed card 11; `support-main-quest-dungeon-quest-steps` |

## Detail from questsbasic 04 (stuck-quest sweep)


**Waiting on:** owner design for each item below (packs outdoors, calmed foes, player spells), and the dungeon action
work for the main quest. The basic quest cards A to D (2026-11-28 to 2026-12-01) built the bare-bones stand-ins; this
lists what they left out. Table of every quest command and its status: `work/notes/20261201-184222.md`, made by
`tools/quest_sweep/quest_sweep.py`.

### Still stuck (quests that can stop)

- **Main quest globals set by dungeon action 31** (Mantellan Crux, Lysandus' Tomb): Doom only logs the action.
  Blocks S0000009, S0000016, S0000988 (and with them the main quest's end). See `dungeon-action-set-quest-global.md`.
- **Main quest permanent places not run**: castles and main quest dungeons were never entered in a quest run
  (`Place permanent`, 26 quests). See `support-main-quest-dungeon-quest-steps.md`.

### Stand-ins to replace

- Outdoor ambushes (`create foe` outdoors): a planned pack near the player since `outdoorpacks` 01 (was one Imp); ignores Daggerfall's chosen
  spot; can be lost on fast travel and is not asked for again (22 quests need such a kill).
- Item given to an outdoor ambush foe: since `questsbasic` 05 (batch 23) the first leader drops it once as a pile
  Doom shows, and later waves carry no copy. 10 quests: K0C00Y07, K0C30Y03, Q0C4XY04, R0C11Y19, R0C30Y25, R0C4XY23,
  R0C60Y24, S0000007, S0000009, S0000012.
- `_BRISIEN` was played in parts, not in one game (`work/notes/20261201-195509.md`): New Game start-up, Lady Brisienna
  placed and met by Use (`_S.06_` set), and the letter's town gate. Not seen: the letter text itself, and the trip to the
  real tavern. The cure quests were not played.
- Calmed foe (`restrain foe`, 24 quests): the pack vanishes; it cannot be talked to or attacked later.
- Foe teams, infighting, spells cast on foes: ignored in Doom.
- Named spell casts (`cast X spell do`, 3 quests): count when their task is reached, not on a real cast at a target.
- ~~Teleport into a building with no start point stops at its door~~: since questsfull 02 (`work/notes/20261203-163829.md`)
  Doom goes in through the door to its landing (shown with a test event; no shipped quest teleports into a
  building, all go to dungeons). Arrival already says "You are transported." after the loading screen.
- Quest item on a moving dungeon piece does not ride it.
- Living followers of a dead quest leader vanish on leave and return.
- ~~Guild quest turn-in~~: questsfull 1 played N0C00Y12 from the Mages Guild's Quests window to the reward; on turn-in
  Doom showed the guild window (menu 7). quest_foes.py full walks into a House2 (its scout building, 8325798) unless
  --guild names the guild (8325824); a plausible cause of the old report (`work/notes/20261205-233006.md`).

### Not run (believed to work, never exercised in a paired run)

- `dropped item at place` (5 quests), `use item do` (52), `prompt multi` (16, main quest), `play video` (3),
  disease and cure quests ($CUREVAM, $CUREWER), travel to a real remote town for a quest. (A real remote dungeon was
  played to the reward in questsfull 02: L0B10Y01, `tools/quest_travel/`.)
