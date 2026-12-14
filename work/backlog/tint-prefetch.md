# Prepare gun colours when a save loads and when a gun arrives unseen

Priority: unknown
Feature: Gun materials
Section: Inventory
Summary: (on hold) On hold while the gun colour system is rebuilt.

**On hold.** Owner (2026-12-13): "Gun colors, this isn't done. We're rebuilding this whole system. This needs to be put on
hold."

**Model:** sonnet.

From the `materialtint` 02 card, "Prefetch on inventory add and save load"; the owner answered "yes it should".

## Background (facts, not from the owner)

- Equipping a gun whose coloured frames aren't ready pauses the game until they are (about 0.15-0.6 s the first time).
- Taking a gun off the ground prepares its frames. A shop or reward gun is prepared only when its picture is drawn, and
  loading a save prepares nothing outside a test flag (`DoomerfallDoomItems.cs:363`, `:501`; `dd_tint.cpp`).

Done when:
- After a load, the guns the player carries are prepared in the background.
- A gun that arrives any way (shop, reward) is prepared without its picture being drawn first.
- Equipping a prepared gun causes no pause (give the measured time).

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
