# Townspeople live and stop at real buildings, in as many places as intended

Priority: medium
Feature: unknown

Draft, not approved. Priority: medium (proposed). Model: opus. Lane: `townspeople` 05.
Feature: Townspeople
Closes: 20261212-townsfolk-near-rng-by-value.md; 20261212-homes-patrol-doorless-buildings.md; 20261206-no-path-walks.md

Two bugs found by the research (`work/notes/20261210-townspeople-research.md`, B1 and B2):

- Repeated random draws. Roamers visit 2 places instead of 3, and guards patrol 2 stops instead of 4.
- Homes and guard stops can be cemetery walls and other places with no street door. People appear and vanish there, and in
  Gothway Garden this causes all 53 walks that have no path.

The people already seeded in each town will change. Townspeople the player has killed stay dead.

Done when:
- In the City of Daggerfall, every roamer has 3 different places and every guard 4 (or as many as the town has), and nobody's
  home, workplace or stop lacks a street door.
- The Gothway Garden check has no walk without a path, or the notes list each one left and why.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done and what remains.
