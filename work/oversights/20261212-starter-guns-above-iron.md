# New characters may start with guns better than Iron

Priority: medium
Feature: Ammo and ammo tiers
Summary: Verdict: unverified; may be the converted class weapon (see open owner question).

Source: 20261212-233537-r1-materials (card 01.opus.weapon-material-tints).

**What is wrong:** The owner rule "Starter Doom guns are Iron" (gamedesign/damage.md:24, decision 2026-11-27) may be broken. In every New Game of that run, the inventory before any pickup held a Silver Chainsaw and a Steel Shotgun next to an Iron Plasma Rifle.

**Evidence:** review/placed-gun-material/run/save-df.log line 202: `ui: inventory before: 8 carried ... Silver RLChainsawPickup, Steel RLShotgunPickup, Plasma Rifle`.

**What it could break:** A new character starts with better-than-Iron weapons. These may be Daggerfall class starting weapons converted to Doom guns, which the rule may not cover. Likely related to the open owner question `questions/20261212-starting-class-weapon.md`. The agent did not investigate the source.

**Confidence:** low to medium.
