# Replay the main quest dungeons fast and out of sight

Priority: unknown
Feature: Main quest
Order: 4
Summary: the dungeons Haiku finished play again by themselves, unseen and as fast as possible, as a weekly test.

Draft, not approved. Model: opus. Lane: `questbot` 04.

**Runs after:** `questbot` 03, merged.

The bot already logs every command it is given. Turn the dungeons Haiku finished into tests that play again by themselves, with no model, so a
change that breaks the main quest is noticed.

The key is speed. Cut the waiting between commands, then find out how much faster than real time Doom and Daggerfall can run together
without changing what happens. Nothing may show on the owner's screen. If the two can't run faster together, say what limits them and keep the
fastest version that works.

Compare what happened (the quest step was reached, the item was received), not exact timing.

Owner's words (2026-12-13):

> Replaying yes but maybe we can do it fast somehow. Maybe cut away the delays from the replays. Also this would have to be in a set of "intensive" or "integration" tests possibly that we only run once weekly or so if it proves to take a lot of time and effort. We might need an invisible fast version of this. Really, the key would be - can we have the test replay in a way that is invisible and very fast.

Done when:
- One command replays every dungeon Haiku finished, unseen, and says which passed and where each failed one stopped.
- The notes give each dungeon's replay time next to Haiku's original time, and what limits the speed.
- Breaking one quest step on purpose makes its dungeon fail.
- `test-procedures.md` lists it with the weekly tests, with how long it takes.

Links: `work/notes/20261124-120622-qa-bot.md` (section 9, replay), `test-procedures.md` ("Weekly: main quest health").
