# Random outdoor packs may come back after a cleared visit

Priority: unknown
Feature: unknown

Source: 20261204-004705, card 05a.opus.treadmill-gone-marker.md

What is wrong: random outdoor packs cannot stay dead across visits through Doom's table until the outdoor packs redo gives each pack the same ids on every visit.

Evidence: `DoomerfallMonsters.OnDeath` returns early for packs with `pack.random` ("A random outdoor pack's dead are not kept: the pack is forgotten once the player leaves it"). Doom's new "gone" records and corpse rows only help if the same ids come back.

What it could break: a cleared random pack could return on a revisit if the redo makes up new ids.

Confidence: medium; it may already be part of the 05b redo's design.
