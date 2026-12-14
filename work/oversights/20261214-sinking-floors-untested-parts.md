# Sinking floors: saving partway down and monsters on the tile are untested

Priority: low
Feature: Dungeon traps, trapdoors and moving parts
From: notes/20261214-112016.md

Sinking floors now sink (`sinkingfloors` 01). Not tested: saving and loading while the floor is moving, monsters standing on it, and 68 of the 69 dungeons that have
one. All 69 use the same dungeon block, so they should behave the same. The floor also passes through the stairs below it, which may look odd.

**It isn't proven that they should sink at all.** Daggerfall Unity has no code for this movement and leaves them still. The owner asked on 2026-12-14: "Is this a DFU oversight?
Are we sure this is a bug we fixed and not new feature we added?" A research agent found no source saying what the original Daggerfall does. Daggerfall Unity probably
missed it (about 60%): it handles odd movement codes like this one case by case, and nothing in it says the floor should stay still. Until someone checks, this is new
behavior and not a confirmed fix.

To settle it: in the original Daggerfall (DOSBox), in The Web of Trogdred (Alik'r Desert), step onto the tile on the ledge above the staircase. See whether it sinks, how
far, and whether it comes back up. UESP's file format page and the dfworkshop forum refused the agent, so they are unread.

Confidence: these are untested, not known to be broken.
