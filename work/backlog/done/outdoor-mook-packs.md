# Outdoor mook packs (exterior encounters and ambushes)

Priority: unknown
Feature: Outdoor packs
Section: Late development polish
Closed: 2026-12-13, finished: the outdoor grid packs in lane outdoorredo 02 and 03, also used by quest ambushes
Summary: exterior encounters and quest ambushes use real packs; not built (one-Imp stand-in for quests). (owner, 2026-11-28)

**Not built (owner, 2026-11-28: "we need to make sure to document what isn't done in our backlog, so specifically
exterior mook packs and using them in ambushes").**

- There is no exterior mook pack system: the encounter planner, monster list and dead-id tracking are dungeon-only
  (`randomencounters` 01 built only dungeon rest ambushes).
- Outdoor random encounters (town at night, wilderness) are suppressed.
- Outdoor quest ambushes: `questsbasic` 01 stands in with a single Imp-like quest leader. Replace it with real packs.

Draft card: `work/refinement/outdoorpacks-01.md` (not yet approved). Related: outdoor guard bots
(`gamedesign/decisions/20261124-outdoor-guards.md`), `quests-full-version.md`.
