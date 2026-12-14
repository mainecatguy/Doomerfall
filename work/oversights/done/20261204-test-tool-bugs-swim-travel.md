# Two test tools give false results

From the note taker, run 20261204-053642 (`mapshape` 02), 2026-12-04.

- `tools/outdoor_water/run_swim_test.py`: the Swimming check compares use counts before and after, but a level-up during the run resets the count to 0, so it reports FAIL although the skill rose (seen 3 times on 2026-12-04). It could hide or fake a swimming regression. Confidence high.
- `tools/fast_travel_arrival/run_travel.py`: it finds the Doom window with EnumWindows from the calling process, which cannot see the quiet_run private desktop. Launched the way AGENTS.md says, it always fails with "could not find this run's Doom window". It works only when the whole script runs inside quiet_run. Confidence high.
