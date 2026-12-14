# Actors spawned from DD_BridgeFrame may be destroyed by prediction rollback

Priority: medium
Feature: unknown
Summary: Verdict: quest foes could vanish; unverified.

Severity: medium. Verdict: backlog (unverified).

What is wrong, evidence, what it could break, confidence (original report, line 16 of the old index, repeats: 0):

**Actors spawned from `DD_BridgeFrame` may be destroyed by UZDoom's prediction rollback.** `DD_BridgeFrame` runs after `P_PredictClient`, so UZDoom 5 treats anything spawned there as spawned while predicting and destroys it, and restores players from a snapshot. This crashed the guards work until it called `P_UnPredictClient()` first. `DD_MonstersFrame` (quest foes) and `DD_TownsfolkFrame` also spawn from there. Reported by the guards lane (`work/notes/20261124-002144-guards.md`). Confidence medium: townspeople pass their tests, so the effect may be rare or masked by respawning.
