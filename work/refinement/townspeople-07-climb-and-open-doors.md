# Townspeople climb or open a door when there's no other way

Priority: medium-low
Feature: unknown

Draft, not approved. Priority: medium-low (proposed). Model: opus. Lane: `townspeople` 07, after 06.
Feature: Townspeople

When a townsperson has no ordinary path, they climb over what's in the way or open a door. Both cost a lot in the path search,
so they are a last resort. The player sees them do it.

The owner's request, as recorded 2026-12-10 (a summary, not a quote): wanderers will climb over an object, at a high pathfinding
cost, if necessary. When calculating whether something is climbable, check that it goes up without protrusions blocking movement,
so there is no overhang. NPCs climb over the fence or open the door if that's the only path they can find. Also allow door
opening.

Done when:
- In a run, one townsperson climbs a fence and another opens a door, each with no other way through, and nobody climbs anything
  with an overhang.
- People with an ordinary path still take it.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done and what remains.
