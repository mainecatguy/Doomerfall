# Gun drawing caches have no check on their contents

Priority: medium
Feature: Gun materials
From: queue/gunflash/done/05.opus.review-the-precalculations.md
Closed: 2026-12-14, by 01.opus.stays-correct.md in lane guncache

ddflash::ReadPrep (dd_flash.cpp) and Analyse/AlignCached (dd_tint_core.cpp) check only lengths and ranges for .ddfl and .ddtc entries. Evidence (run 20261214-093111): flipping 256 pixel bytes in a .ddfl entry gave 61,019 wrong pixels (e5c, same after restart); one changed byte per .ddtc entry gave 194,109 wrong pixels in the metal looks (e5d). No log line either time. Breaks: after any disk or copy damage a gun is drawn wrong until the next build. Two games also write through the same <gun>.ddfl.tmp name (problem 6), so a mixed write is possible. Confidence: high, reproduced in the game. Notes: work/notes/20261214-093111.md.
