# Doom item used from Daggerfall inventory may be lost if Doom inventory is not restored after load

Priority: high
Feature: unknown
Closed: 2026-12-13, no fix needed, from reading the code and not run: levelup 03, work/notes/20261212-092935.md
Summary: Verdict: possible inventory loss; about 50% confidence, needs a load test.

Severity: medium. Verdict: backlog (unverified).

What is wrong, evidence, what it could break, confidence (original report, line 118 of the old index, repeats: 0):

[20261128-081059] A Doom item used from Daggerfall's inventory has its Daggerfall record removed, so one that stays in Doom's inventory (such as an unfitted DRLA mod pack) could be lost if Doom's inventory is not restored after a Daggerfall load. Evidence: UseFromDaggerfall in UZDoom/src/dd_items.cpp and OnUsed in DoomerfallDoomItems.cs; not tested. Confidence: about 50%.
