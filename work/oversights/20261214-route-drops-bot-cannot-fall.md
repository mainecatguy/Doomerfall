# Some test bot routes go down drops the bot can't fall off

Priority: low
Feature: Dungeons
From: notes/20261214-104327.md
Summary: 504 of 44,298 route drops in 33 dungeons never let the test bot fall; most are small, a few are very large and may be wrong links.

The test bot follows route data written with each dungeon map. In 24 of the 33 dungeons checked, 504 of its drops off a ledge never let the bot fall, even with the
`dungeonpits` 01 fix. Most are 25 to 60 units on ramps and stairs, and do no harm. A few are very large and nobody has looked at them: Tristore Laboratory
(3684, 1596, 1344) to (3708, 1596, 0), and Mantellan Crux (-3564, 108, -578) to (-3564, 132, -1344). Those may be links the converter shouldn't make.

**What it could break:** the test bot could get stuck, or a check of whether a place can be reached could say yes when the player can't get there. The game itself isn't affected.

**Not tested:** the other dungeons (about 4,800), and a rerun of the main quest walks in Wayrest and Woodborne Hall with the fixed bot
(`mqrun.py` and `mqrun3.py` in `D:\dev\DoomDaggerfall-loop\review\questbotb-session`; their `q.py` must point at the main checkout's `tools/qa/qa.py`).

**Confidence:** low to medium that the large ones are wrong links.

Links: `work/notes/20261214-104327.md`, `tools/dungeon_converter/drop_census.py`, `XBuildNodes` in `tools/dungeon_converter/ExactShape.cs`.
