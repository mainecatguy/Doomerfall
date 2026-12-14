# Sinking floors: saving partway down and monsters on the tile are untested

Priority: low
Feature: Dungeon traps, trapdoors and moving parts
From: notes/20261214-112016.md

Sinking floors now sink (`sinkingfloors` 01). Not tested: saving and loading while the floor is moving, monsters standing on it, and 68 of the 69 dungeons that have
one. All 69 use the same dungeon block, so they should behave the same. The floor also passes through the stairs below it, which may look odd.

It is a guess that they should sink at all: Daggerfall Unity has no code for this movement and leaves them still. The owner is asked about that in the question list.

Confidence: these are untested, not known to be broken.
