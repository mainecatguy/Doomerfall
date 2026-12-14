# The game freezes the first time a gun is equipped, again after each update

Priority: low
Feature: Gun materials
From: queue/gunflash/done/05.opus.review-the-precalculations.md

A gun's firing pictures are only made when it is first held with ammo loaded, and the game waits: median 44 ms, the Widowmaker 0.4-0.5 s, on a very
fast machine. It happens again after every build that recompiles the gun drawing code, because the saved files are stamped with the build time, not a
method version. The stamp also misses changes in `dd_tint_png.cpp`. Suggested: make them in the background when a gun is seen or picked up, and use a
version raised by hand. The owner accepted 80 ms for drawing the Widowmaker (2026-12-14); this wait is separate. Notes: work/notes/20261214-093111.md,
problems 3 and 4. Related: `work/backlog/town-cache-version-key.md`.
