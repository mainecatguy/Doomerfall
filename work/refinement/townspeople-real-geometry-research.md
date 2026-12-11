# Research: townspeople pathfinding on the real map, and why they crowd and loiter

**Priority:** owner to set. **Model:** opus. Not approved. Research first: report back, change nothing in the game.

Owner (2026-12-10): our townspeople need to pathfind on the real sector geometry, but it must be efficient. Explore
doing that, and report back if you find real problems. This may explain other serious problems with NPCs: I often see
about 20 NPCs crowding around the same building, making it hard to navigate. They loiter there going nowhere and doing
nothing. Loitering NPCs have no idle animations or real chores, so they look bugged or stupid.

Background: our scheduled townspeople (`Doomerfall/Townsfolk.cs`) route over Daggerfall Unity's automap grid
(`CityNavigation.cs`), which was made for random wandering and doesn't match the real map. In Gothway Garden it seals an
open cemetery, and our code gave people homes inside its door-less wall pieces
(`work/notes/20261210-gothway-yards-research.md`).

Find out and report:
1. How to path townspeople on the real converted map geometry efficiently (where the walkable data comes from, what it
   costs to build and to search, per town and per frame), and any real problems with it.
2. Why many townspeople crowd around one building: the cause, with evidence from code, logs or a run.
3. Why they loiter doing nothing, and what in the schedule makes them stand still.
4. Other NPC problems the automap grid or the schedule causes that you find on the way.

Done when:
- A note in `work/notes/` answers 1–4 with evidence (code lines, logs, measurements), and proposes cards to fix them
  for the owner to approve.

Related: `work/refinement/townspeople-climb-and-open-doors.md` (climbing over obstacles and opening doors) builds on the
pathfinding this card proposes.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
