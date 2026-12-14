# Treadmill placeholder overworld packs may still spawn beside grid packs

Priority: unknown
Feature: unknown

What is wrong: the old outdoor branch removed the treadmill's placeholder overworld packs (`dd_treadmill.cpp` BuildSeeds, read from the DDWLDCFG `packchance`, `packsize` and `classes` settings), citing an owner rule of 2026-12-02 that the overworld has no standing packs of its own. That code is still on integration and in the new outdoor packs branch.

Evidence: report 20261205-174224-r1-outdoorredo. Test runs saw no extra monsters near Privateer's Hold. The DDWLDCFG data was not checked.

Could break: if a shipped DDWLDCFG lump lists classes, those seeded packs would appear alongside the grid packs and add to density.

Confidence: low to medium that it matters.
