# Town and dungeon cache has no converter version key, so fixes never reach cached places

Priority: high
Feature: unknown
Summary: Verdict: converter fixes never reach cached places; confirmed.

Severity: medium. Verdict: needs a fix card (confirmed: no version key in dd_towncache.cpp).

What is wrong, evidence, what it could break, confidence (original report, line 67 of the old index, repeats: 4):

[20261128-000336-r1-exteriorcollision] The town cache has no converter version or hash check, so converter changes silently fail to reach anyone whose cache already holds that town and fixes can look broken in play tests. Evidence: UZDoom/src/playsim/dd_towncache.cpp has only last_write_time eviction and no version comparison. Confidence: high.
