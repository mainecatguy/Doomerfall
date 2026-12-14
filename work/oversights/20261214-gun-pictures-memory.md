# Gun pictures take several hundred MB for one gun

Priority: medium
Feature: Gun materials
From: queue/gunflash/ran/05.opus.review-the-precalculations.md

The prepared firing frames are kept in memory as three whole 640x480 pictures each (about 3.7 MB a frame). The Widowmaker SMG has 106, about 390 MB, and
the game's peak memory was about 580 MB higher with it than with the Combat Shotgun (1083 to 1666 MB). The 256 MB limit only frees other guns, and the
loaded cache files count against no limit. Could run out of memory on a smaller machine. Suggested: keep the frames in their stored, cropped form. Old
cache files are also never deleted. Confidence: high, measured once. Notes: work/notes/20261214-093111.md, problems 5 and 7.
