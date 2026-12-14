# Converted dungeons have solid space where Daggerfall has air

Priority: high
Feature: unknown
Closed: 2026-12-14, by 01.opus.invisible-walls-open-air.md in lane dungeonair
Summary: Verdict: needs a fix card.

Source: 20261204-200853-r1-playercollision (card 01.opus.daggerfall-map-player-collision.md).

**What is wrong:** the exact-shape converter is not as faithful as assumed. Some places are solid in Doom's map at body height where Daggerfall's capsule is free.

**Evidence:** 302 of the 572 remaining player ramp samples (tools/player_collision/ramp_trace.py; work/notes/20261204-200853.md section 2). In Privateer's Hold at about 1012,940, floor 624: lines 2703/4769/7031 border a sector carrying 3D floor control sector 3441. Its bottom is 286.5 and its top is the plane z = 3120 - x - y (1167 at this spot), about 350 units from where that face meets floor height (around x+y = 2484). At 713,523 floor 409.5 and 729,1003 floor 411, the sector under the point has floor 1152 / 1344 with no 3D floor reaching down.

**Could break:** invisible walls the player cannot get past in many dungeons, whatever the body rule.

**Confidence:** high that Doom's map is solid at these points; medium on the cause (sloped 3D floor planes tagged into sectors outside their face's footprint, or stacked levels not split).
