# Spells on monsters survive saving and loading

Priority: medium
Feature: unknown

Draft, not approved. Priority: medium (proposed). Model: opus. Lane: `magic` 10.
Feature: Spells against enemies
Closes: 20261212-spell-immunity-lost-on-load.md

A monster that is paralyzed, silenced, pacified or charmed should still be so after a save and load, with the same time left.
Also check that titans and quest enemies are still immune to these spells after loading a save made in a dungeon. If some of
this already works, say so and fix only the rest.

Owner's words:
- Owner (2026-12-06): "It should be saved in the zdoom tactical state with the monster states. It should be a doom monster state
  now. We need to do this. Send to PO for refinement."
- Asked whether that means a spell on a monster is saved with Doom's other monster state. Owner (2026-12-09): "yes"

Done when:
- A test casts each of the four spells, saves, loads, and shows the same monsters affected with the same time left.
- After loading in a dungeon, a titan and a quest enemy still shrug the spells off.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done and what remains.
