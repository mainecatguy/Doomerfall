# Ammo hits look different

Priority: critical
Feature: Ammo and ammo tiers
Order: 6
Held: F14 is working on proposals for the owner to look at
Summary: each ammo's hit looks like its material. F14 proposes the effects first.

**On hold:** F14 is making proposals, with the sprites or animations to look at (owner, 2026-12-13). Draft, not approved. Model: opus. Lane: `ammotypes` 06.

**Runs after:** `ammotypes` 02, for Ebony Sand.

Give each ammo a hit effect that looks like its material. The owner picks from F14's proposals, except Dwemer's, which is settled: Schism's heavy rifle
incendiary ammo effect, only for looks.

Owner's words (2026-12-13):
- "I want the same color as the plasma shotgun muzzle flash and the plasma shotgun hit projectile effects for Silver ammo, I also want
  that hit effect extracted into our Wad, so that we can use it in our game if DRLA is not loaded, I do have permission to do that"
- "Elven Fine Buck: 2x buck, 60% damage, smaller hit effect" ("Elven" is now named Moonstone)
- "Mithril: Standard buckshot hit effect, high damage."
- Ebony Sand: "So acts as a pellet multiplier by like 10x but with a different hit effect that is like sand"
- "refinement/ammotypes-06-hit-effects.md should go to F14 to do some research on it, I want him to come up with proposals and share the sprite graphics or animations for the proposed hit effects, which should look like the materials. Except dwemer which will be here below."
- Dwemer: "The small explosion was intended to be completely cosmetic. Similar to the heavy rifle incendiary effect from Schism which I believe we already pulled into our mod for some other purpose." and "Heavy rifle incendiary ammo effect from schism."

Done when:
- Silver shells and bullets hit with the plasma shotgun's effect, from files in our mod, and it still shows with DRLA not loaded. The
  notes list the copied files.
- Dwemer Bullets hit with Schism's heavy rifle incendiary ammo effect. It does no damage and never hurts the player.
- Every other ammo hits with the effect the owner picked.
- Moonstone's hit is smaller, Ebony Sand's looks like sand, and Mithril's is the normal one.
- Many sand hits at once cost no visible frame drop.

Links: `work/notes/20261213-ammo-types-proposal.md` (numbers), `work/notes/20261213-ammo-types-owner-words.md` (the whole talk, in order).

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
