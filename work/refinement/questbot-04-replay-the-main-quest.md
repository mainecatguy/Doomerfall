# Replay the main quest runs as an automatic test

Priority: unknown
Feature: Main quest
Order: 4
Summary: the main quest runs Haiku finished can be played again without a model, as a regular test.

Draft, not approved. Model: opus. Lane: `questbot` 04.

**Runs after:** `questbot` 03, merged.

The bot already logs every command it is given. Turn the stages Haiku finished into tests that play again by themselves, with no model, so a
change that breaks the main quest is noticed.

Compare what happened (the quest step was reached, the item was received, the stage ended), not exact timing.

Owner's words (2026-12-13): "okay so now we need to get more work cleared for Orchestrator to do. One big thing is getting quests and main quests working. Where are we on that? We also need to create a bot to test all main quests somehow. Automated tests and/or even an ability for a Haiku instance to actually move a player around and interact with things through commands."

Done when:
- One command replays every stage Haiku finished and says which passed, and where each failed one stopped.
- Breaking one quest step on purpose makes its stage fail.
- `test-procedures.md` says how to run it and how long it takes.

Links: `work/notes/20261124-120622-qa-bot.md` (section 9, replay), `test-procedures.md` ("Weekly: main quest health").
