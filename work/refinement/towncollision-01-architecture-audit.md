# Town collision: why didn't anything catch these? (architecture audit)

Priority: unknown
Feature: Solid collision that matches Daggerfall
Summary: report only. Find out why a building with no collision and buildings with sky-high collision got through without any check catching them.

Draft, waiting for the owner's review. Model: opus. Lane: `towncollision` 01. Runs before `towncollision` 02, which fixes the buildings and adds a test.

In Gothway Garden, looking at the Doom collision meshes:
- one building on the east side of town has no collision mesh, and the player can walk right through it;
- roughly on the other side of town, two buildings have collision meshes that go infinitely high into the air.

Nothing caught these, which makes the owner concerned that something is very wrong in the architecture. Audit how town collision is made and checked, and report what lets problems like these through. Change no code.

Done when:
- A report in `work/notes/` explains why these three buildings came out wrong, and why no existing check caught them.
- The report says what would have to change, in the architecture and in the checks, for problems like these to be caught.

Owner's words (2026-12-15):
- "Take another card to refinement, issues with town gen, in gothaway garden, when we look at the doom collision meshes, one building on the east side of town has no collision mesh and can be walked right through. On the other side of town ish, two buildings I see still have collision meshes that extend infinitely high in the air. We should have a test that would catch this thing. This also makes me concerned that we're doing something very wrong architecturally to not be catching this already. We need an architecture audit for that first, as a separat ecard."

Links: `work/queue/townoverhangs/held/01.opus.town-overhang-3d-floors.md` (an older card on sky-high collision over town overhangs).

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done and what remains.
