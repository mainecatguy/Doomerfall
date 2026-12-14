# Loading a town save with the city watch around was never tested

Priority: medium
Feature: Saving and loading
From: notes/20261214-savecrash.md

Not a known fault: a gap in the testing. The city watch are saved as extra players, like the palace guards whose saves crashed on loading until
2026-12-14 (8adbda98). The fix should cover them, but the one old town save tried is refused because its map has changed. They may also be missing
after loading, as castle guards are (`20261214-castle-guards-gone-after-loading.md`). To check: call the watch in a town, save, load, and see that it
loads and whether the guards are there. Also, most of the loads checked for that fix ran only about 10 seconds.
