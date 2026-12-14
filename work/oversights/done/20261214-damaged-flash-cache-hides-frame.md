# Damaged firing-frame cache entry hides the gun frame for good

Priority: medium
Feature: Gun materials
From: queue/gunflash/done/05.opus.review-the-precalculations.md
Closed: 2026-12-14, by 01.opus.stays-correct.md in lane guncache

In UZDoom/src/dd_tint.cpp FlashPrep, when ddflash::ReadPrep rejects a stored entry, an empty layer set is kept in memory for every later set of that gun. The entry is removed from the in-memory file without setting dirty, so the damaged entry stays on disk. Evidence: run 20261214-093111 cases e5b-header and e5b-header-rerun (D:\dev\DoomDaggerfall-build\gunflash05): CSHOB0 was all zero pixels in all 90 sets, again after restart, while the log said worked out again. Breaks: the gun vanishes on that firing frame for every ammo and metal until the next game version. Confidence: high, reproduced in the game. Notes: work/notes/20261214-093111.md.
