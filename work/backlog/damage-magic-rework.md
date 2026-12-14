# Damage magic rework

Priority: unknown
Feature: Casting spells
Section: Magic
Summary: designed (Schism and Walpurgis spells, formula decided); not a high priority. Mapping proposal: `work/notes/20261212-damage-spells-mapping-proposal.md` (owner, 2026-12-04).

**Designed; not a high priority (owner, 2026-12-04).** Mapping proposal card (Schism and Walpurgis spells): `work/notes/20261212-damage-spells-mapping-proposal.md`. Formerly waiting on owner design. The owner set this apart from non-damage magic on 2026-11-25. Direction (owner,
2026-12-02): damage magic uses the elemental spells of Schism's spellcasters; Schism is required, otherwise damage magic
is deactivated. Proposal: `work/notes/20261202-schism-damage-magic-proposal.md`; formula decided 2026-12-03 (cost 1/500,
about 3x damage; `gamedesign/decisions/20261203-damage-magic-formula-owner.md`). Waits on the mod compatibility
work (DRLA, Schism and Walpurgis loading together).

Daggerfall's damage spells (Destruction: Damage Health/Fatigue/Spell Points, Continuous Damage, Disintegrate, Drain and Transfer attributes, Vampiric) were balanced against Daggerfall melee. DRLA weapons such as a ~1600 RPM minigun out-damage any stock spell by orders of magnitude, so stock damage magic would never be worth casting. The owner expects to rework it completely.

Facts to start from:

- Stock effects live in `daggerfall-unity-master/Assets/Scripts/Game/MagicAndEffects/Effects/Destruction/`. Damage is rolled per effect from the spellmaker's base + per-level dice, with elements (fire, frost, shock, poison, magic) and delivery (caster, touch, target at range, area at range, area around caster).
- Daggerfall's resistances and tolerances are already in the Doom sheet (`DFB_SHEET_RESIST_*`, `DFB_SHEET_TOLERANCE`), so element rules can apply on the Doom side.
- The skills proposal (`work/notes/20261125-skills-armor-proposal.md`) leans toward Destruction also covering energy weapons, which couples spell and energy-gun balance.

Owner answers (2026-12-03):

- Damage spells scale with the spell's base Daggerfall damage only ("That's it"), and get a Schism effect.
- Which effects: "Whatever can be mapped somehow onto Schism." Wholesale conversion is allowed: for example Disintegrate
  could become Schism's earth or stone magic and be relabelled. Fact for that: in Daggerfall, Disintegrate has no
  magnitude, only a chance (`Disintegrate.cs`: `SupportChance`); the damage effects (Damage Health and the like) have
  magnitudes. A converted chance-only effect would need a magnitude defined for it.

Owner decisions (2026-11-25):

- Damage spells and new effects may cost under one magicka point per target; see "Fractional magicka".
- Dispel Undead and Dispel Daedra left this plan for `work/future-ideas.md`.
- Drain and Transfer "could still work". Facts: Drain lowers one of the target's attributes until healed; Transfer does the same and raises the caster's same attribute by the amount taken (Transfer Health instead damages the target and heals the caster each magic round). Both target others only. Doom monsters have no attributes, so on monsters each attribute needs a Doom meaning (for example Strength to monster damage, Speed to monster speed) for the drain half; the caster's half already works in Daggerfall.

**Proposal ready (2026-12-12):** `work/notes/20261212-damage-spells-mapping-proposal.md` (mapping, damage numbers). Its open questions are in `work/questions-unchecked.md`.
