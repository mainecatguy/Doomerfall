# Monsters moved across the town/overworld handoff lose their kept status after a load

Priority: unknown
Feature: unknown

From the outdoor packs redo (run 20261204-192912), 2026-12-04.

**What is wrong:** monsters kept because they were moved, carried across the town-map/overworld handoff, come back after a load as untouched and vanish when the player walks away and back. Two monsters stored on leaving DDT07154 ("2 stored as changed") came back "kept live" after the load, then were dropped as untouched (pureload runs, twice).

**Cause (inferred):** `dd_treadmill.cpp:701` sets `SpawnPoint = Pos` at the handoff; the kept-live path in `DDTreadmill_ApplyChunk` (~2861) relies on `Park`, whose `IsTouched` then sees an unhurt, non-hunting monster as unchanged.

**What it could break:** object permanence across a load for any monster whose only change was being moved through the handoff (outdoor packs, monsters near towns). Blocks the outdoor packs redo's pureload check (FAIL 2 of 4).

**Confidence:** medium-high (reproduced twice, mechanism from code).
