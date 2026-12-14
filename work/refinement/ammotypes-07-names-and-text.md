# The new ammos have names and descriptions

Priority: critical
Feature: Ammo and ammo tiers
Order: 7
Summary: names such as Steel Slugs and Ebony Black Powder, item text, and the manual.

Draft, not approved. Model: opus. Lane: `ammotypes` 07.

**Runs after:** `ammotypes` 04, because the text uses its measured numbers.

Use the names and text in `work/notes/20261213-ammo-types-proposal.md`, "Item descriptions". Where a measured number turned out different, use the measured one. Leave out
"quiet" for Moonstone and Mithril unless `elven-ammo-quiet` has been built. The text is the flash-layers session's proposal, which the owner has not commented on.

Owner's words (2026-12-13): "We also will need the items to be described". The names are the owner's, in `work/notes/20261213-ammo-types-owner-words.md`; "Elven" is now named
Moonstone, "Orcish" Orichalcum.

Further clarification (2026-12-13): "Also I want the elven ammos to not have Elven in the name just Gemini Rounds and FIne Buckshot or whatever". So Moonstone's shells are named Fine Buckshot and its bullets Gemini Rounds, with no material in the
name.

Done when:
- The inventory, shops, pickups in Doom and the HUD all use the new name for the same ammo, and old saves show it too.
- Each shell and bullet's info text says what it does.
- The manual's ammo section covers every ammo type.

Links: `work/notes/20261213-ammo-types-proposal.md` (numbers), `work/notes/20261213-ammo-types-owner-words.md` (the whole talk, in order).

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
