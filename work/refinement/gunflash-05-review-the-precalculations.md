# Review when gun drawing is precalculated, where it's stored, and how it stays correct

Priority: critical
Feature: Gun materials
Order: 5
Summary: a report for the owner on when the precalculations are made, where they are kept, and how they are maintained and invalidated.

Draft, not approved. Model: opus. Lane: `gunflash` 05 of 5, after `gunflash` 01 to 04 are on `integration`. Report only: change no code.

Explain how the finished code handles its precalculated gun data, plainly enough for the owner to review without reading the code.

Owner's words (2026-12-13): "for precalculate step take a task for us (a part 5 in integration) to review when the precalcs are generated,
where we store them, how we maintain and invalidate them."

Further clarification (2026-12-08): "we need to have some kind of fast hash so we notice if the cache gets out of date"

Done when:
- A report in `work/notes/` says, for each kind of precalculated data: when it is generated and how long that takes, where it is stored and
  how big it gets, what keeps it up to date, and what makes it invalid.
- The report says what the player would see in each case where the data is missing, out of date or damaged, such as a first run, a changed mod
  or a new version of the game. Each was tried in the game, not only read in the code.
- It lists any problems found, with a suggestion for each, for the owner to decide.

Links: the notes from `gunflash` 03 and 04.
