# The main quest replay test fails at random

Priority: medium
Feature: Main quest
From: notes/20261214-savecrash.md

`python tools/mainquest/replay.py --break mq05` passed only 2 of 5 full runs on the engine with the save fix. mq10 failed in the other three, and mq05 once. mq10 is
also unreliable without the fix (1 of 3 alone, against 2 of 3 with it). The machine was busy with other builds and games, the likely reason, not
proven. While it fails at random it cannot show whether a change broke the main quest. To check: several runs on an idle machine, then find why mq10 fails.
