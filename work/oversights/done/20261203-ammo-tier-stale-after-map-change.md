# Ammo tier level can be stale after a map change

Priority: medium
Feature: unknown
Closed: 2026-12-14, Checked, not a bug: bugfix 08, CHANGELOG.md.

Severity: medium. Verdict: backlog (unverified).

What is wrong, evidence, what it could break, confidence (original report, line 36 of the old index, repeats: 0):

[20261127-130007] Ammo tier level can be stale after a map change: Doom rolls ammo tiers from one 'last level received' value (`DoomerfallAmmo.zs:17,37,89-96,140-141`) that survives map changes while the new level arrives later (`dd_items.cpp:812-846`). With towndanger, town outdoors (e.g. 20) and interiors (e.g. 2) differ widely, so a pickup converted right after a map change could roll the wrong tier, and that tier persists in saves. Confidence medium (code reading). Check at the towndanger merge.
