# Exact collision: effects on the player and monsters

Priority: unknown
Feature: Solid collision that matches Daggerfall
Section: Late development polish
Summary: slopes and limits once collision matches the models; separate from the converter. (owner, 2026-12-02)

Owner (2026-12-02): treat this as a separate problem from making collision match Daggerfall's models
(`dungeonshape` 02). Not started; do not mix it into the converter work.

When the exact-shape converter keeps every model face as it is, some floors are steeper than today's maps allow.
Questions, from `work/notes/20261202-221452.md` ("Questions for the owner" 2):

- Floor slopes between 45 and 70 degrees (1.1 to 3.5% of dungeon face area): the player already walks them (70-degree
  limit in `DoomerfallClimb.zs`); monsters keep UZDoom's 45-degree default, so they slide off or stop at the edge.
  Options: monsters keep 45, monsters get 70, or the converter caps slopes as today.
- Floors over 70 degrees: thin strips the player is pushed off or climbs.
- The player's square collision box against exact sloped planes (planes are read at points, not over the box).

Waiting on: `dungeonshape` 02 results, then owner design.
