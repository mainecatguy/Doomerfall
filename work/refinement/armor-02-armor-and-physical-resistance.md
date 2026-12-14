# Armor reduces physical damage

Priority: high
Feature: Armor and resistances in combat

Draft, not approved. Priority: high (proposed). Model: opus. Lane: `armor` 02, after `armor` 01.
Feature: Armor and resistances in combat

Daggerfall armor does nothing against Doom monsters today. Make it cut physical damage, and make Frost resistance count as
physical resistance.

- Armor: the formula and table in `work/notes/20261127-armor-dr-table.md`, using the player's armor now and the area level.
- Physical resistance: every Frost resistance source at 1/5, added up, at most 25%
  (`work/notes/20261126-armor-resistance-rerun.md`, section 2).
- Both apply to physical hits only, and multiply with each other and with Willpower.
- Each physical hit wears one armor piece, chosen by hit weight, at 1/30 of Daggerfall's rate. A broken piece stops counting.
  Fractions of damage and wear carry over, so small hits add up.

Owner's words:
- Owner (2026-11-26): "physical resistance is multiplicative with other sources, it caps at 25%, physical resistance = 1/5 of
  frost resistance"
- Owner (2026-11-26): "Yes resist frost is Resist physical at 1/5 magnitude same for spell making and resist frost spells if
  they exist. Everything gets converted at 1/5th."
- Owner (2026-11-27): "Very good let's run with this proposal for damage"

Done when:
- A test shows damage taken matching the table for several suits at several area levels, with physical resistance on top, other
  damage types untouched by armor, and wear at the stated rate.
- A run of both games shows the same Doom monster hurting an armored player less than an unarmored one.
- The manual has a short Armor entry that covers Frost resistance.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done and what remains.
