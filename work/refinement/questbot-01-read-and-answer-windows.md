# The test bot reads and answers Daggerfall windows

Priority: unknown
Feature: Main quest
Order: 1
Summary: the bot can read any Daggerfall window as text, answer it, and see its active quests.

Draft, not approved. Model: opus. Lane: `questbot` 01.

**Runs after:** nothing. It can run at the same time as `questbot` 02; both add commands to `tools/qa/qa.py`.

The test bot can move and fight in Doom, but it can't read or answer Daggerfall's windows, so it can't talk to anyone or take a quest. Give it
commands to read the open window as text, pick a choice, type an answer, and list its active quests, journal and inventory.

Keep replies short, because a small model will read them.

Owner's words (2026-12-13): "okay so now we need to get more work cleared for Orchestrator to do. One big thing is getting quests and main quests working. Where are we on that? We also need to create a bot to test all main quests somehow. Automated tests and/or even an ability for a Haiku instance to actually move a player around and interact with things through commands."

Done when:
- Using only bot commands, the bot takes a quest from a person, reads its message, answers yes, and sees the quest in its journal.
- It can also fast travel, rest, use and drop an inventory item, and type an answer to a riddle.
- None of it runs in a normal game.

Links: `work/notes/20261124-120622-qa-bot.md` (the bot's design and what its prototype did), `work/notes/20261204-020211.md` (fight commands, and
Haiku driving it). The bot is `tools/qa/qa.py`.
Earlier draft of this part: `work/notes/20261124-120622-qabot-cards/02.opus.daggerfall-windows-and-one-quest.md`.
