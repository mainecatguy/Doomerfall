# Monster hits use Daggerfall's resistances by damage type

Priority: high
Feature: Armor and resistances in combat; Damage numbers and damage types

Draft, not approved. Priority: high (proposed). Model: opus. Lane: `armor` 01.

Each monster hit on the player carries a damage type, and Daggerfall's matching resistance reduces it.

- Types: Physical, Thermal, Shock, Poison, Magic. Nothing deals Frost to the player.
- Which attack is which type: the mapping table in `work/notes/20261126-monster-damage-types.md`, changed by the owner's later
  words below: anything listed as Fire or Frost is Thermal, and Baron and Hell Knight projectiles are Magic. Unknown or untyped
  damage is Physical.
- How much each resistance cuts: the Thermal, Shock, Poison and Magic table in
  `work/notes/20261126-armor-resistance-rerun.md`, section 2.
- All the factors multiply, with Willpower last.

Owner's words:
- Owner (2026-12-14): "Send it to a new research agent I can chat with directly to generate a proposal for damage types for DRLA monsters and colorful hell
  enemies both specifically."
- Owner (2026-11-26): "Cacodemons let's treat as half fire damage. Imp projectile is fire damage."
- Owner (2026-11-26): "Nothing deals frost damage anymore. Fire is now Thermal damage in case we ever deal frost damage at some
  point and something resists it. Fire Resistance is now Thermal Resistance."
- Owner (2026-11-26): "Barons and HKs are now Magic damage"
- Owner (2026-11-27), on the damage proposal: "Very good let's run with this proposal for damage"

Waiting on:
- The proposal for DRLA and Colorful Hell monsters, `work/notes/20261214-monster-damage-types-proposal.md`, being made in its own session with the owner.
- The type of the Cacodemon's other half.

Done when:
- A test shows a hit of each type cut by its own resistance by the table's amount, and untyped damage counted as Physical.
- The manual says which monsters deal which type and what resists it.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done and what remains.
