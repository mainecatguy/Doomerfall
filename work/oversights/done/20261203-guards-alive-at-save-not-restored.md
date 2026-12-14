# Guards alive at a save are probably not restored into Doom after load

Priority: medium
Feature: unknown
Closed: 2026-12-14, by 01.opus.guards-after-loading.md in lane guardsload

Severity: medium. Verdict: backlog (unverified).

What is wrong, evidence, what it could break, confidence (original report, line 80 of the old index, repeats: 0):

[20261128-025401-r1-restenemies, 20261128-025401-r2-restenemies] Guards alive at a save are probably not brought back into Doom after a load, so a player could escape guards by saving and loading. Evidence: DD_GuardsLeaveLevel in dd_guards.cpp removes guard bots at a level change and only PlayerEntity.SpawnCityGuard relays guards; a plain load shows guards alive 0, and whether Daggerfall restores its copies was not checked. Confidence: low-medium (r1), medium (r2).
