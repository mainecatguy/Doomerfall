# Haiku plays the main quest through the test bot

Priority: unknown
Feature: Main quest
Order: 3
Summary: a Haiku player goes through every main quest stage by playing it, and reports what is broken.

Draft, not approved. Model: opus, with Haiku as the player. Lane: `questbot` 03.

**Runs after:** `questbot` 01 and 02, both merged.

Today's main quest test sets each step by itself, so nothing checks that a player can actually do the steps in Doom. Have a Haiku instance
play every main quest stage with the bot's commands: talk to the people, travel, find the items, kill the enemies and turn it in.

The existing stage test can start each stage, so a stage that can't be finished doesn't stop the later ones. God mode is allowed. Report
what is broken; don't fix the game in this card. Prove one stage first, then do the rest.

Owner's words (2026-12-13): "okay so now we need to get more work cleared for Orchestrator to do. One big thing is getting quests and main quests working. Where are we on that? We also need to create a bot to test all main quests somehow. Automated tests and/or even an ability for a Haiku instance to actually move a player around and interact with things through commands."

Done when:
- The notes have one line per main quest stage: finished by playing, finished with help (and what help), or stuck (where and why).
- Every stuck stage has steps to reproduce it and the evidence.
- The notes give the time and tokens each stage took.

Links: `work/notes/20261212-171357.md` and `work/notes/20261212-154909.md` (every stage, its steps and places), `test-procedures.md` ("Weekly: main quest
health"), `work/notes/20261124-120622-qa-bot.md` (the bot's design).
