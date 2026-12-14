# Townspeople find their way on the real map

Priority: medium
Feature: unknown

Draft, not approved. Priority: medium (proposed). Model: opus. Lane: `townspeople` 06, after 05.
Feature: Townspeople

Townspeople plan their walks on Daggerfall's automap, which doesn't match the town you walk in: gates are sealed and some props
count as open ground. Plan walks on the real converted town instead, and make the search fast enough not to cause hitches. The
research covers how and what can go wrong: `work/notes/20261210-townspeople-research.md`, section 1 and cards 6 and 7.

The owner's request, as recorded 2026-12-10 (a summary, not a quote):
townspeople need to pathfind on the real sector geometry, but it must be efficient.

Done when:
- A two-day check of the City of Daggerfall shows no walk through something solid in Doom's map, and people walk through Gothway
  Garden's cemetery gates.
- No search takes more than 2 ms of a frame in live play, with times before and after in the notes.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done and what remains.
