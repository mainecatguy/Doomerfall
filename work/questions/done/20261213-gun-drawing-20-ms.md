# What the 20 ms covers

For gun drawing under 20 ms in the worst case, does that mean getting all of one gun's frames ready when you equip it or change its
ammo?

**Why I'm asking.** It decides whether the graphics card work is needed. A single frame already takes only a few ms. All 78 frames of the
Storm Uzi, the slowest gun today, take about 600 ms the first time and 76 to 171 ms even with everything cached in memory.

---

Feature: Gun materials
Holds up: work/refinement/gunflash-02-audit-and-simple-speedups.md, work/refinement/gunflash-03-precalculate.md, work/refinement/gunflash-04-gpu.md
From: work/notes/20261213-ammo-and-flash-handover.md
Closed: 2026-12-13, gamedesign/decisions/20261213-gun-drawing-20-ms-owner.md

The times are for one material on one worker (`work/notes/20261208-141947.md`). Reading it as the whole gun is the flash-layers session's.
