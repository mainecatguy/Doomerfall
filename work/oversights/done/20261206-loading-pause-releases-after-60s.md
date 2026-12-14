# Daggerfall loading pause releases after 60 s

Priority: medium
Feature: unknown
Closed: 2026-12-13, fixed and proven in a paired run: levelup 03, work/notes/20261212-092935.md
Summary: Verdict: conversions of 150 s seen.

What is wrong: Daggerfall's bridge pause (DoomerfallLoadingPause) releases after 60 s without a Doom state. A genuine Doom load hold longer than 60 s makes Daggerfall resume its game clock and effects while Doom is still frozen.

Evidence: 120 s hold test log shows 'loading: Daggerfall released, resumed True' at +60 s (run 20261206-021439, card b3.sonnet.loading-pause-and-townspeople).

Could break: time, effects and saves desync between engines on slow loads.

Confidence: medium.

Seen again 2026-12-12 (mainquest 02): The Sahulessa Hermitage, a random dungeon for S0000503, took 120,875 ms to convert (`review/mainquest-run/run/enter-uz.log`). Four other conversions in that run took 12 to 24 s.
