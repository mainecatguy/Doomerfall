# 2026-12-01: Outdoor guard bots across Doom level changes, and how a crime ends

**Question.** Doom drops every guard bot when its level changes (entering a building, town map to overworld, load).
What happens to Daggerfall's outdoor city watch guards then, and how does a crime end?

**Verdict: Follows clearly** (kept after challenge). Surrender is settled design; that it cannot happen today is a
build gap to fix, not an open owner question.

**Answer.** Follow Daggerfall Unity exactly. Daggerfall keeps its outdoor guards while the player is inside (DFU only
suspends the exterior) and destroys them when the location unloads (travel away). Whenever Doom is back in that
exterior, every guard Daggerfall still has there comes back as a hostile guard bot where Doom last had it (Doom reports
positions on leaving the map; built). Guards Daggerfall dropped do not return. A guard Doom killed stays dead, with
Daggerfall's corpse. A crime ends by Daggerfall's own rules: surrender, court and jail, or the location unloading.

**Rests on.**
- Pillar: "Daggerfall owns permanent state everywhere except the live state of the current area."
- `gamedesign.md` Crime row: "Daggerfall governs reputation, bounties, surrender, and court/jail; hostile guards pursue
  and fight like Doom bots."
- Owner 2026-11-28: "rules as Daggerfall ... guards get mad at you and defend themselves for the same reasons as
  daggerfall"; "exactly the same as Daggerfall; high priority" ([details](20261128-guards-daggerfall-rules-owner.md)).
- `gamedesign.md` object permanence: things "don't disappear, pop out of existence, or appear from nowhere."
- Owner 2026-11-27: corpses follow Daggerfall ([details](20261127-corpses-as-daggerfall-owner.md)).

**Challenge.**
- *Guards returning at the old spot after an interior visit:* could be read as guards "waiting" unnaturally. But that
  is exactly what DFU does, the owner said "exactly the same as Daggerfall", and permanence forbids them vanishing.
  Holds.
- *Hidden system / architecture:* the guard list round trip and position report are already built; no new system.
  Holds.
- *Surrender never offered today.* DFU offers surrender from `EnemyAttack` when a guard reaches the player, but
  Daggerfall's guard copies are inert in a bridge session, so the offer never fires. This does not open a design
  question: the Crime row names surrender as Daggerfall's, and the owner wants guards exactly as Daggerfall. Whether
  surrender exists is settled. The missing piece is wiring: Doom owns guard positions, so Doom must tell Daggerfall
  when a guard bot reaches the player and Daggerfall must then run its own surrender check and popup. Mapping DFU's
  reach check to Doom distances is ordinary engineering. Until that is built, a crime can end only through travel or
  other Daggerfall paths. Report it as a known gap or backlog item (high priority, per the owner), not as an owner
  question.
- *Exact DFU end conditions* (what resets on unload, and whether bounties persist) come from DFU's code, not from this
  entry. Read them there and do not invent them.

**Flag.** The owner's 2026-11-28 guard rule is in no topic file (no guards or crime topic file exists). Only the
`gamedesign.md` Crime row covers part of it. Whoever records owner answers should fold it in.

**Unsure.** Whether DFU itself saves spawned city watch guards across a save and load, which decides what "every guard
Daggerfall still has" means after a load.
