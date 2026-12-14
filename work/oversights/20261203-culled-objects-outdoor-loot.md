# Daggerfall object culling moves outdoor loot, enemies and NPCs away

Priority: medium
Feature: unknown
Summary: Verdict: still walks only StreamingTarget children.

Severity: medium. Verdict: backlog (unverified).

What is wrong, evidence, what it could break, confidence (original report, line 183 of the old index, repeats: 0):

[20261202-010431-r2-questsbasic] Daggerfall's object culling (CulledGameObjectManager) moves outdoor loot, billboards, enemies and static NPCs more than about 2060 Daggerfall units from the player under an inactive CulledObjectsParent, so Doomerfall code that scans StreamingTarget's children misses them and could lose or duplicate state (DoomerfallPiles is fixed in commit 7bae88b1; DoomerfallItemsOutdoor's Doom listing still leaves culled piles out). Evidence: review/quest-foes/run/a3-df.log, every copy of pile 2000054 has parent CulledObjects and is inactive. Confidence: high for piles, unknown for the others.
