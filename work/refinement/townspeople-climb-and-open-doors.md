# Townspeople climb over obstacles or open doors when there's no other path

**Priority:** owner to set. **Model:** opus. Not approved.

Owner (2026-12-10): wanderers will climb over an object, at a high pathfinding cost, if necessary. When calculating
whether something is climbable, check that it goes up without protrusions blocking movement, so there is no overhang.
NPCs climb over the fence or open the door if that's the only path they can find. Also allow door opening.

Today a trip with no walkable path is dropped and the walker hidden (`Townsfolk.cs` `Route()`); Gothway Garden has two
closed-off yards with 53 such trips in two days (`work/notes/20261204-053643-townspeople.md`).

- **Climbing** is a pathfinding step with a high cost, so it's used only when no ordinary path exists. A climbable
  obstacle has a clear vertical rise with no overhang above it, and room to stand on the far side.
- **Doors** can be opened as a path step, also at a cost.
- Climbing and door opening are visible in the world, not a teleport.

Done when:
- The Gothway Garden schedule sweep has no trips dropped for lack of a path (or the notes list each remaining one and
  why).
- In a real run, a townsperson is seen climbing a yard fence and another opening a door, and none climbs anything with
  an overhang.

Context: `work/questions/20261206-no-path-walks.md` (closes when this is done), `work/notes/20261210-gothway-yards-research.md`.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
