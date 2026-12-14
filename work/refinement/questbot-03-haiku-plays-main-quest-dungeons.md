# Haiku plays the main quest dungeons, one at a time

Priority: unknown
Feature: Main quest
Order: 3
Summary: a Haiku player does each main quest dungeon from its own save, with a very powerful character, and reports what is broken.

Draft, not approved. Model: opus, with Haiku as the player. Lane: `questbot` 03.

**Runs after:** `questbot` 01 and 02, both merged.

Today's main quest test sets each step by itself, so nothing checks that a player can actually do the steps in Doom. Make a save at the start
of each main quest dungeon, with that stage's quest active and a very powerful character who has plenty of tools. A separate Haiku plays each
one with the bot's commands, from the entrance until that dungeon's quest step is done. It has god mode, the `kill` command and the setting from
`questbot` 02 that kills hostiles in its way. Those are normal here and don't count as help.

Each dungeon stands alone, so one that can't be finished doesn't stop the others. Nobody plays the whole game through. Prove one dungeon
first, then do the rest. Report what is broken; don't fix the game in this card.

The saves can go out of date as the game changes, so make them with a script that can make them again.

Owner's words (2026-12-13):

> We also need to create a bot to test all main quests somehow. Automated tests and/or even an ability for a Haiku instance to actually move a player around and interact with things through commands.

Further clarification (2026-12-13):

> "Haiku plays through the main quest" may be very ambitious. We might have it do just checkpointed plays through each main quest dungeon with a very powerful character with lots of tools. So by checkpointed I mean... we aren't going to try to have Haikus get through the whole game, just one dungeon with a pre-existing save.

> haiku also gets god mode and a kill enemy command. It maybe just autokills hostiles that damage it. That way it can keep the test moving.

> yeah maybe just it autokills any hostile that would collide with it and then goes around doing stuff in god mode. That sounds easy to implement. The autokill enemies who hit it is fine but might be more complicated.

Done when:
- One command makes the saves again, one for each main quest dungeon.
- The notes have one line per dungeon: finished by playing, finished with help (and what help), or stuck (where and why).
- Every stuck dungeon has steps to reproduce it and the evidence.
- The notes give the time and tokens each dungeon took.

Links: `work/notes/20261212-171357.md` and `work/notes/20261212-154909.md` (every stage, its steps and dungeons), `test-procedures.md` ("Weekly: main
quest health"), `work/notes/20261124-120622-qa-bot.md` (the bot's design).
