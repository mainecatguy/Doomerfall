# Invisible walls in dungeons where Daggerfall has open air

Priority: high
Feature: unknown

Draft, not approved. Priority: high (proposed). Model: opus. Lane: `dungeonair` 01.
Feature: Solid collision that matches Daggerfall
Closes: 20261204-converted-dungeon-solid-where-df-air.md

In some dungeon spots Doom's map is solid at body height where Daggerfall has open space, so the player hits a wall that isn't
there. In the seven test dungeons 302 sampled spots did this on 2026-12-04, some in Privateer's Hold. Count again first, since
the converter has changed since then, then fix the cause in the converter.

Owner's words: Owner (2026-12-04): "Do not compromise the fidelity of the converter, instead change player collision if we have
no choice. ... We cannot ever compromise the meshes themselves, we adapt the character shape to fit them, that's a road to hell"

This card makes Doom's map more faithful to Daggerfall's models. It never bends them to fit the player.

Done when:
- The notes give the count before and after for the seven dungeons, and no spot is left solid for this cause, or each one left is
  listed with why.
- The other converter checks are no worse.

Links: `agent/playercollision-20261204-200853` (notes `work/notes/20261204-200853.md`, section 2, and `ramp_trace.py`).

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done and what remains.
