# The test bot finds its way to people, items, enemies and exits

Priority: unknown
Feature: Main quest
Order: 2
Summary: one command takes the bot to a quest person, item, enemy or exit, in dungeons, towns and buildings.

Draft, not approved. Model: opus. Lane: `questbot` 02.

**Runs after:** nothing. It can run at the same time as `questbot` 01; both add commands to `tools/qa/qa.py`.

The test bot can only walk to coordinates, only in dungeons, and gets stuck on monsters and some corners. Give it commands that take it to a named
person, item, enemy or exit, opening doors and fighting what blocks it on the way, so a whole dungeon takes tens of commands, not hundreds.

It must move as a player does, through the player's own input. Flying is allowed only where a player would need Levitate, which isn't built
yet. Owner (2026-11-27): "Get a todo in the list to give QA bot a fly ability since it doesn't have levitate yet."

Owner's words (2026-12-13): "okay so now we need to get more work cleared for Orchestrator to do. One big thing is getting quests and main quests working. Where are we on that? We also need to create a bot to test all main quests somehow. Automated tests and/or even an ability for a Haiku instance to actually move a player around and interact with things through commands."

Done when:
- In god mode, the bot walks from the start of Privateer's Hold to the exit and out, without teleporting.
- In a town, it walks from the gate into a building and up to a named person inside.
- In one main quest dungeon, it reaches the quest's person, item or enemy.
- Each run's report lists every place it got stuck, flew or teleported.

Links: `work/notes/20261124-120622-qa-bot.md` (the bot's design and what its prototype did), `work/notes/20261204-020211.md` (fight commands, and
Haiku driving it). The bot is `tools/qa/qa.py`.
Earlier drafts of this part: `work/notes/20261124-120622-qabot-cards/01.opus.privateers-hold-start-to-exit.md` and `03.opus.fight-and-explore-commands.md`.
