# A safe dungeon entrance: little or no enemy near the way in

Lane: `encounters`. Model: Opus. Read `gamedesign.md`'s randomness principles first ("Randomness" and "Adding things to
random pools"). DRAFT for owner approval.

The player can arrive straight into a fight. Owner (2026-11-28): "the entry room to a dungeon should contain a weaker
encounter than the rest of the dungeon, or no enemies. The player shouldn't immediately spawn into immediate danger.
This doesn't extend beyond the entry room. When we're dealing out enemies, similarly, if we get to the entry room, we
need to stop or only deal out greatly reduced value enemies to that location. The entry room would be the room with an
area transition. If the area transition is connected to a hallway, try to just ensure like the first 500 units are
clear. Maybe we do this by units of distance, so, like, maybe 7 times the length of doom guy up to or until you hit a
door or other barrier that 'ends' the room."

Rules:
- **Entry zone:** around every area transition into the dungeon (every entrance, not only the one used), the walkable
  space within 500 Doom units of walking distance (about 7 x Doomguy's height of 56 + margin), stopping early at a door
  or other barrier that ends the room. Computed by the converter or planner from the map, the same every time.
- **Enemies in the zone:** placements inside it get at most 30% of their normal points (owner, 2026-11-28, for
  "greatly reduced"); if that buys nothing, they stay empty. Placed monsters never stand in the zone otherwise
  (escorts, crowding and moved points stay out of it).
- **Nothing is lost:** points taken from the zone go to the nearest placements outside it, through the planner's
  existing Move rules, so the dungeon's total army is unchanged.
- Monsters that later walk into the zone (awake packs hunting the player) are fine.

Done when: a planner test over many dungeons shows entry zones at 30% points or empty and the army total unchanged; a
paired run arriving in Privateer's Hold, Scourg Barrow and two other dungeons shows no monster within the zone at
arrival.
