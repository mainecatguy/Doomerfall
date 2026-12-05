# Outdoor monster deaths are reported with DFB_WORLD_NONE, never EXTERIOR

Severity: medium. Verdict: backlog (unverified).

What is wrong, evidence, what it could break, confidence (original report, line 172 of the old index, repeats: 1):

[20261201-184222-r1-questsbasic, 20261201-184222-r2-questsbasic] Doom reports the death of an outdoor monster with context DFB_WORLD_NONE, never DFB_WORLD_EXTERIOR, so Daggerfall code that branches on WORLD_EXTERIOR for a monster death never runs. Evidence: UZDoom/src/dd_monsters.cpp:912 sends NONE whenever the monster is not in an interior or dungeon space; other dependents not checked. Confidence: high that the context is NONE.
