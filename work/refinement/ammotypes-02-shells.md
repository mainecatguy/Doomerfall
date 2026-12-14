# Shells: slugs, fine buck and sand

Priority: unknown
Feature: Ammo and ammo tiers
Order: 2
Summary: Steel Slugs, Dwemer Centurion Slugs, Moonstone Fine Buck, Adamantium pellets and Ebony Sand.

Draft from the flash-layers session, not approved. **Waiting on:** `ammotypes-01`. Nothing is open. **Model:** opus.

## Owner's words

> Steel becomes Slugs (all damage on pellets the player would get concentrated into a slug)
> Dwemer Centurion Slugs (all damage on pellets the player would get converted to 2 slugs)
> Elven Fine Buck: 2x buck, 60% damage, smaller hit effect
> Ebony Sand: I'm thinking finegrained, behaves more like shooting something with sand, limited range but very high damage. [...]
> Adamantium Penetrators- Chance to penetrate on the buckshot, half as many shots, more damage per shot

- "Also I want fewer pellets to generally equal more accuracy (except elven double buck, it keeps its accuracy), so Slugs as an idea
  make the shotgun rather accurate."
- "I don't THINK a sawed off shotgun would be super perfect even with a slug."
- On sand's spread: "Make it a lot less accurate. "A lot" being like... I dunno 4x the normal hit area for the sand. (Area, not radius)"
  and then "yeah use the cap" (never more than 4.5 degrees wider in either direction).
- "Adamantium take to 120%"

The full talk, with the order these were decided in, is in `work/notes/20261213-ammo-types-owner-words.md`.

## What to build

The pellets, damage, spread and falloff in `work/notes/20261213-ammo-types-proposal.md`, "Shells". Adamantium passing through enemies,
Orichalcum's bleeding and everything Daedric are in `ammotypes-04`.

Done when:
- Each of these shells fires its pellet count per barrel. A Double Shotgun fires 2 Steel Slugs or 4 Centurion Slugs, and a Quad Shotgun
  never fires fewer than 4 projectiles.
- A table in the notes gives the measured damage against one zombieman at 6, 12, 18 and 24 m from a Combat Shotgun, a Shotgun and a
  Double Shotgun, next to the proposal's figures.
- Firing Ebony Sand from the largest shotgun at Shotguns 100 into a crowd costs no visible frame drop. The notes give the frame times.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
