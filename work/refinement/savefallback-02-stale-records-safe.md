# Old kill and pickup records never break the game

Priority: very low
Feature: Saving and loading
Held: as worded, this card is dangerous: its goal is too broad and underspecified, and agents given goals like that break things (owner, 2026-12-14). On hold for now.
Summary: after an update, records of what the player killed and took may point at monsters and items that changed or no longer exist; make sure that never breaks the game.

Draft, waiting for the owner's review. Priority: very low (the owner's). Model: opus. Lane: `savefallback` 02, after `savefallback` 01.

When a save's Doom half is left out after an update, the records of what the player killed and took are kept. Because the world is made from fixed seeds, a changed map can make those records point at different monsters and items, or at nothing.

Owner's words (2026-12-14):
- "PROBABLY the game would keep working without dying because we mainly serialize what you killed or took but also if those records were preserved at all they'd be kinda scrambled."
- "I'd rather give them a chance at persistence"
- On the line "a record that no longer matches anything must not break the game": "That puts a huge burden on the agent split that into its own card very low priority"

Done when:
- A save whose records of kills and pickups no longer match its maps loads and plays without errors or crashes, in a dungeon and in a town.
- The notes list each way a mismatched record could break the game, and which ones were fixed.

Links: `work/queue/savefallback/01.opus.load-daggerfall-save-alone.md`.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done and what remains.
