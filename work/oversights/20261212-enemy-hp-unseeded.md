# Enemy max HP is rolled from the unseeded shared generator, so the same encounter may differ in HP run to run

Priority: medium
Feature: unknown
Summary: Verdict: unverified.

Enemy max HP is rolled from the unseeded shared generator. EnemyEntity.SetEnemyCareer rolls max health, and the city watch extra 3 to 6 levels, before the seeded loot block added by seeds 02. If Doom uses Daggerfall HP for a spawned enemy in a bridge session, the same encounter can have different HP run to run. Not checked whether Doom reads this value. Source: 20261212-150803-r1-seeds. Confidence: low to medium.
