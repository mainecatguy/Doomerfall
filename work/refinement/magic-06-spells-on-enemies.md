# Magic 6: spells on enemies

Draft for owner review, 2026-12-04 (revised). Lane: `magic`. Model: Opus. Card file when approved: `work/queue/magic/06.opus.spells-on-enemies.md`.
In the release (owner, 2026-12-04). Rules: 2026-11-25 in `work/backlog/magic-effects-on-enemies.md`. Needs magic 01
(merged). Soul Trap is magic 05; damage spells are magic 04.

Doom monsters are Doom actors, so each effect needs a Doom-side version: the spell's projectile or area carries the
effect and Daggerfall's rolled magnitude and duration, and Doom applies it to the monsters it hits. Daggerfall's
resistances and saving throws are not ported to Doom; do not try to apply them here (owner: that would fall apart or give
an incoherent system).

Build:

1. **Paralyze** freezes the monster for the duration.
2. **Silence becomes Ranged Attack Suppression:** affected monsters cannot use ranged attacks. If DRLA's custom attack
   states make this too complicated or problematic, stop and report it for the owner to reconsider.
3. **Detect Enemy, Treasure and Magic** mark things on the automap.

Assess first, build only if balanced:

4. **Pacify and Charm** (generic: one of each works on any monster). The owner worries they are overpowered with
   slaughter-sized packs. Assess their balance first. If they look problematic, build nothing for them and report back
   with why and what might balance them. Build them only if they clearly are not a balance problem.

Out of scope: the artifacts that spawn friendly monsters (Sanguine Rose, Skull of Corruption); there is no friendly
monster system (backlog).

Done when: a paired test casts Paralyze, Ranged Attack Suppression and the three Detect spells on DRLA monsters and shows
each working for its duration and ending; the notes give the Pacify and Charm assessment (and their test, if built).
