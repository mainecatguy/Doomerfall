# 2026-12-06: Crowd spells follow Doom's wall rule; Charm, Silence and the spell marker stay as built

**Verdict: Owner decided.** Answers the choices the magic 06 run made on its own (notes `work/notes/20261206-014542.md`).

- Spells through walls. Owner: "Doom rules." A crowd spell does not reach monsters behind walls: it needs a line of sight
  from its centre, as Doom's splash damage does. (Daggerfall Unity's area spells ignore walls; this one takes Doom's rule.)
- Charm (the monster counts as another species while charmed, so it and its old pack fight by Doom's infighting rules,
  and it never targets the player). Owner: "good".
- Silence on DRLA monsters (attack animation and sound still play, but missiles are removed and ranged damage is zeroed).
  Owner: "Good".
- The `doomerfall-crowd-1` spellbook marker (unmarked spellbook spells get standard crowd settings on load). Owner: "Fine."

Added 2026-12-09 (owner): the spell affects the nearest monsters to its centre that Doom's splash would reach. A touch
spell centres on the touched monster, or right in front of the player at the reach of Doom's basic punch; a range spell
centres where it hits.
