# DRLA at area level 30 (2020 mooks) leaves UZDoom at about 0.5 tics per second

Priority: medium
Feature: unknown
Summary: Verdict: threatens the pack pillar; check if normal play reaches it.

Severity: medium. Verdict: backlog (unverified).

What is wrong, evidence, what it could break, confidence (original report, line 168 of the old index, repeats: 0):

[20261201-181407-r1-corpsekeep] Possible performance cliff: DRLA at area level 30 in Privateer's Hold (2020 mooks), killing 846 monsters in about 6 tics left UZDoom at about 0.5 tics per second for over 3 minutes while Daggerfall Unity ran normally. Evidence: bridge tic= lines in review\corpsekeep\run\log-first.txt (tic 277 to 382 over about 200 s); not investigated. Confidence: slowdown real high, matters in normal play low to medium.
