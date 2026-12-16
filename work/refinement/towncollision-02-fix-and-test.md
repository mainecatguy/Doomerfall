# Town collision: fix the Gothway Garden buildings, and a test that catches it

Priority: unknown
Feature: Solid collision that matches Daggerfall
Summary: fix the building with no collision and the two with sky-high collision in Gothway Garden, and add a test that would catch this.
Held: waits for the architecture audit, `towncollision` 01.

Draft, waiting for the owner's review. Model: opus. Lane: `towncollision` 02, after `towncollision` 01.

In Gothway Garden, one building on the east side of town has no collision mesh and can be walked through, and roughly on the other side of town, two buildings have collision that goes infinitely high. Fix them, and add a test that would catch these problems.

Done when:
- In Gothway Garden, the east-side building is solid, and the two buildings' collision ends at their real height.
- A test catches a building with no collision and a building with collision far above its model, and fails on the old Gothway Garden map.

Owner's words (2026-12-15):
- "in gothaway garden, when we look at the doom collision meshes, one building on the east side of town has no collision mesh and can be walked right through. On the other side of town ish, two buildings I see still have collision meshes that extend infinitely high in the air. We should have a test that would catch this thing."
- "We need an architecture audit for that first, as a separat ecard."

Links: `work/refinement/towncollision-01-architecture-audit.md`.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done and what remains.
