## 2026-12-03: Jumping 75 perk, recheck [skills][jumping]

Question (`work/questions/20261203-jumping-75-perk.md`, run `20261128-040751-r1-jumpfollowup`): the old Jumping 75 perk
("Falling no longer hurts you.") went away with the fall-damage curve. Jumping now has perks at 25, 50 and 100 and none
at 75. Leave 75 empty, or add a new perk (which)? Rejudged from scratch; this replaces
[the earlier entry](20261203-jumping-75-perk.md), which said "no such rule is written".

- **Verdict:** Follows clearly (75 gets a perk; it does not stay empty) / Not determined (which perk).
- **Answer:** Jumping 75 needs a new perk, because the owner's general skill rule gives every skill a perk at 25, 50,
  75 and 100. Leaving 75 empty is struck. Which perk it gets is the owner's design. Until he names one, 75 stays empty
  as built, as a known gap, not as a decision.
- **Rests on:**
  - `work/backlog/skills-in-doom.md`, "General (owner, 2026-11-25)": "Each skill grants a perk at 25, 50, 75 and 100,
    besides its continuous scaling."
  - Owner, Q&A item 6 (verbatim in `work/notes/20261127-owner-answers.md`): "Curve it, make a decision, that decision
    should be so that at a given jump height you can fall 1.5x as far before taking damage". That replaced the old 75
    perk's effect. It said nothing about leaving the 75 slot empty. "75 has no perk now" in `skills-in-doom.md` is the
    agent's description of the build, not an owner rule.
  - Inference: the owner's rule is general and Jumping is one of the skills it covers. The fall curve replaced the 75
    perk's effect, not the rule that 75 has a perk.
- **Challenge:**
  - Does the general rule really cover this case, or did the owner accept an empty slot when he chose the curve? His
    answer was about falling damage only. He was not asked about the slot and did not mention it. Accepting an empty slot
    without being asked would be reading consent into silence. The rule stands.
  - Several skills are "Perks TBD" or placeholders. That means not designed yet, not designed empty, so it is no
    precedent for an empty slot.
  - Should the agent pick a perk? No. A perk is a new mechanic, and nothing in the documents implies a particular one.
    That part stays Not determined.
  - Deferred? No. One perk on one skill is not architecture.
  - Minor? No. A perk is visible to the player.
  - Kept: Follows clearly that 75 gets a perk; Not determined which one.
- **Topic-file check:** the "perk at 25, 50, 75 and 100" rule and the Jumping rules are only in
  `work/backlog/skills-in-doom.md`, not in a `gamedesign/` topic file. Flagged.
