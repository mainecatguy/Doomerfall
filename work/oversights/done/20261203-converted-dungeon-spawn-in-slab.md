# Converted dungeon starts the player inside a 3D-floor slab (Scourg Barrow) or beneath the entrance (Mantellan Crux)

Priority: medium
Feature: unknown
Closed: 2026-12-14, Fixed 2026-12-03 (work/notes/20261203-135151.md): all 4,232 dungeons passed the start check; today's exact maps passed it at 146 of 146 entrances (work/notes/20261204-010258.md)

Severity: medium. Verdict: needs a fix card (dungeonshape work may already cover it).

What is wrong, evidence, what it could break, confidence (original report, line 192 of the old index, repeats: 2):

[20261202-225844-r1-dungeonshape, 20261202-225844-r2-dungeonshape] Scourg Barrow's converted map (today's default grid converter too, not only the new one) starts the player inside a 3D-floor slab and unable to move in a plain UZDoom load, so a main-quest dungeon may start the player stuck if the game uses the same start. Evidence: work/notes/20261202-225844-view.txt, DFXWALK lines for scourgbarrow grid and exact (z 1000, floorz 1344, ceilingz 1056). Confidence: moderate (test used the stock Doom player body and the map's own player-start thing; the running game may place the player differently, e.g. DFPOINTS start or the Doomerfall body).
