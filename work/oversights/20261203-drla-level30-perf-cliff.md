# DRLA's flying gore freezes the game when hundreds of monsters are blown apart at once

Priority: medium
Feature: Load times and performance
Summary: Investigated: the cause is DRLA's gore. The full freeze is unlikely in normal play. Waiting for the owner.

**Owner's words (2026-12-14):** "Investigate the cause of the performance degradation if the save is available and report back about where the problems with performance are."

**Answer (2026-12-14).** It still happens, and the cause is DRLA's gore. A monster that is blown apart throws 40 to 200 pieces. Each piece keeps shedding blood, which stays on the floor for 14 seconds or more. Hundreds of these deaths at once put about 120,000 blood and gore objects in the level.

The original save was overwritten by a later test, so the scene was made again: Privateer's Hold forced to level 30, 2,042 monsters placed, 879 killed at once.

| | Gore on | Gore off (DRLA's "Fancy gore effects" option) |
|---|---|---|
| One game step before the kill (28.6 ms is full speed) | 29 ms | 29 ms |
| One game step in the first second after | 659 ms | 22 ms |
| Longest freeze | 9.3 s | 0.25 s |
| Time to play the next 4.5 seconds of game | 64 s | 4.8 s |

**Where the time goes after the kill**

| Part | Share |
|---|---|
| Blood | 35% |
| Catch-up work: when the game falls behind, it repeats its effects update for every missed step, with no limit | 20% |
| Event scripts, mostly one in the DRLAX add-on | 12% |
| Flying body pieces | 9% |
| General game loop | 8% |
| Our own Daggerfall code | 4% |
| Light beams over dropped weapons | 3% |
| Drawing | 2% |
| Dropped items, dying monsters, DRLA's background scripts | about 1% each |
| Living monsters (few were left) | under 1% |

**Can normal play reach it?** The full freeze is unlikely, because it needs hundreds of monsters blown apart within seconds. A short stutter is plausible when a big explosion hits a dense crowd:
- 25 blown apart at once, among 700 monsters: close to full speed.
- 50 at once: about 2 times too slow for a moment.
- 846 killed at once with none blown apart: no lasting freeze.

**A separate, smaller problem:** about 2,000 monsters already use 11 to 15 ms of each 28.6 ms step here before any kill. A PC half as fast could fall behind in the biggest dungeons with no gore at all. That is an estimate.

**What could be done**

| Change | Gain |
|---|---|
| Turn fancy gore off | Removes the freeze (measured) |
| Limit how much gore exists at once | Probably most of that, and the gore stays (not tested) |
| Limit the catch-up work | Should shorten the longest freezes (two tests disagreed) |
| Turn off DRLA's weapon beams, drawn only for a class our player isn't | About 2 to 8 ms per step in big fights (from the profile, not confirmed by a run) |
| Stop our code searching every object each step | Up to about 10 ms after a mass kill |

**Not measured:** a slower PC, gore in a fight played by hand, and a quiet run with every monster awake. The smaller kill tests ran while the PC was busy, so treat them as approximate. The two main tables come from quiet runs.

---

Technical details, from the investigating agent:
- Gore: `DoomRL_Monsters_Beta_7.3.pk3`, `actors/MonsterGibbers.txt:92`, `actors/MonsterGibs.txt:6`, `actors/MonsterBlood.txt:4, 170, 205, 251`. Switch: server cvar `DRLA_fancygibs`.
- Catch-up: `UZDoom/src/d_net.cpp:2356` and `2309` run `P_RunClientSideLogic()` once per missed tic, uncapped. Present since the vendored 5.0.3 source.
- DRLAX script: `drlax_1.2b.pk3`, `zscript/DRLAX/familiars/FamiliarBase.zscript:54` `WorldThingDestroyed`.
- Beams: `DoomRL_Arsenal_1.1.5.pk3`, `actors/base/ArsenalRarityBeams.txt:5`. Switch: `DRLA_raritybeams`.
- Our searches: `DDTreadmill_Tick` (`dd_treadmill.cpp:3331`), `DD_CreaturesTick` (`dd_creatures.cpp:90`), `DD_TownsfolkTick` (`dd_townsfolk.cpp:332`).
- Profiled a private copy of commit `c9df74ae`. UZDoom alone shows the same cost, without Daggerfall.
- Profiles, scripts and results: `D:/dev/DoomDaggerfall-loop/review/perfcliff/` (`kit/run/gore30lite.prof`, `kit/run/nogore30lite.prof`, `solo/results.txt`).
- Original report: [20261201-181407-r1-corpsekeep], killing 846 monsters in about 6 tics left UZDoom at about 0.5 tics per second for over 3 minutes.
