# Shells: slugs, fine buck and sand

Priority: critical
Feature: Ammo and ammo tiers
Order: 2
Summary: Steel Slugs, Dwemer Centurion Slugs, Moonstone Fine Buck, Adamantium Penetrators and Ebony Sand.

Draft, not approved. Model: opus. Lane: `ammotypes` 02, after `ammotypes` 01 and `projectiletag` 02.

Build the pellets, damage, spread and falloff in `work/notes/20261213-ammo-types-proposal.md`, "Shells", following "Rules these need". Adamantium passing through enemies, Orichalcum's bleeding and
everything Daedric are in `ammotypes` 04.

The numbers are in `work/notes/20261213-ammo-types-proposal.md`. **(owner)** marks what the owner set in words. The rest is the flash-layers session's
proposal, which the owner saw as a table on 2026-12-13.

Owner's words (2026-12-13; "Elven" is now named Moonstone):

> Steel becomes Slugs (all damage on pellets the player would get concentrated into a slug)
> Dwemer Centurion Slugs (all damage on pellets the player would get converted to 2 slugs)
> [...]
> Elven Fine Buck: 2x buck, 60% damage, smaller hit effect
> [...]
> Ebony Sand: I'm thinking finegrained, behaves more like shooting something with sand, limited range but very high damage. [...]
> [...]
> Adamantium Penetrators- Chance to penetrate on the buckshot, half as many shots, more damage per shot

Further clarification (2026-12-13):
- "Also I want fewer pellets to generally equal more accuracy (except elven double buck, it keeps its accuracy), so Slugs as an idea
  make the shotgun rather accurate."
- "I don't THINK a sawed off shotgun would be super perfect even with a slug."
- "those accuracies are fine but Shotgun slug accuracy falling apart at 24m seems a bit bad, think about a change that benefits the
  shotgun as a general rule."
- On sand's spread: "Make it a lot less accurate. "A lot" being like... I dunno 4x the normal hit area for the sand. (Area, not
  radius)". Then, on never adding more than 4.5 degrees in either direction: "yeah use the cap"
- "because the double shotgun fires 2 barrels it still needs to fire 2 slugs when you fire its main thing. Our pellet replacement
  effect needs to not replace the barrels, for example the quad shotgun never when firing all four barrels should fire less than 4
  projectiles even if its firing slugs. I'm saying don't accidentally combine projectiles from multiple barrels as a note."
- "Adamantium take to 120%"

Done when:
- Each of these shells fires its own pellet count per barrel: a Double Shotgun fires 2 Steel Slugs or 4 Centurion Slugs, and a Quad
  Shotgun never fires fewer than 4 projectiles.
- The notes compare measured damage on one zombieman at 6, 12, 18 and 24 m with the proposal, for a Combat Shotgun, a Shotgun and a
  Double Shotgun.
- Firing Ebony Sand from the largest shotgun at Shotguns 100 into a crowd costs no visible frame drop. The notes give the frame
  times.

Links: `work/notes/20261213-ammo-types-proposal.md` (numbers), `work/notes/20261213-ammo-types-owner-words.md` (the whole talk, in order).

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
