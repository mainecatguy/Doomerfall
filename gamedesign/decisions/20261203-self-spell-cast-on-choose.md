# 2026-12-03: Self spells: cast when chosen in the spellbook, or only readied?

Source: `work/questions/20261203-self-spell-cast-on-choose.md` (run 20261203-153059-r1/r3-magic, card `magic` 01).

**Verdict: Follows clearly** (kept after challenge).

**Answer.** Keep it as built: choosing a caster-only spell in the spellbook casts it at once, as Daggerfall does. The
cast key (X) recasts the last spell or casts a waiting item spell. Do not change Daggerfall's `SetReadySpell`.

**Rests on.**
- `gamedesign.md` Magic row: "Daggerfall's spellbooks, spellmaker, magicka costs, and spell effects prevail."
- Owner-approved card scope (`work/backlog/magic-casting-and-self-spells.md`, todo `magic` 01): "Spellbook and
  spellmaker stay Daggerfall's UI."
- Daggerfall Unity's code: `EntityEffectManager.SetReadySpell` says "caster only spells are cast instantly"
  (`if (readySpell.Settings.TargetType == TargetTypes.CasterOnly) instantCast = true;`).
- Inference: casting on choosing is how Daggerfall's spellbook behaves. Option (b), ready-only, changes that behavior
  inside Daggerfall's own code, which goes against the Magic row. So only (a) is left.

**Challenge.**
- *"Spells are cast and fly in real time like Doom attacks"* (same row) could be read as "every cast goes through a
  Doom key". But a self spell cast on choosing is still cast in real time. Self spells do not fly, so that part of the
  line does not apply. The row's own words give the spellbook to Daggerfall. Holds.
- *Feel:* choosing a spell is a deliberate act in a menu, so casting at once does not surprise the player any more
  than it does in Daggerfall. No new system and no ripple effects. Not Deferred.
- *Owner reservation:* none found for this case.

**Flag.** The Magic row is in `gamedesign.md`, and the magic card scope is in an approved backlog/todo file. No
`magic` topic file exists.

**Unsure.** Whether the owner would still prefer one cast key for everything in Doom's faster play. Nothing written
says so.
