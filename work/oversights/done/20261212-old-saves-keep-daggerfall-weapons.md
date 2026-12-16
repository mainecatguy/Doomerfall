# Old saves keep Daggerfall weapons and shields (no conversion on load; mixed-state saves)

Priority: medium
Feature: unknown
Closed: 2026-12-14, Settled: old saves are not supported before release, gamedesign/decisions/20261202-no-old-save-compat-owner.md.
Summary: Verdict: backlog.

Old saves keep Daggerfall weapons. Source 20261212-105532-r1-weaponloot. What is wrong: DoomerfallWeaponLoot runs only when items are created, so Daggerfall weapons and shields already in a save (inventory, stocked shop shelves, generated containers) are not converted on load. Evidence: agent notes. Could break: the rule that no Daggerfall weapon reaches the player anywhere; mixed-state old saves. Confidence: high (severity minor to moderate).
