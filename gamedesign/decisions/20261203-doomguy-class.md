## 2026-12-03: Doomguy class borrows the Warrior's data [classes]

Question (`work/questions/20261203-doomguy-class.md`): Doomguy has no class file, so the built class (`skillcore` 09)
borrows the Warrior's attributes, level-up (advancement) rate, biography questions, backstory text and starting
broadsword. Only the Warrior's hit points were specified. Keep the borrowed Warrior data, or give Doomguy its own
attributes, biography or starting melee weapon (for example none, or fists only)?

- **Verdict:** Not determined.
- **Answer:** The design does not say. What is settled stays as built: Warrior hit points per level, no advantages or
  disadvantages, the owner's skill lists, the skill-based starting gun. Whether the attributes, level-up rate,
  biography, backstory and broadsword stay the Warrior's goes to the owner. Lean, weak: keep the Warrior's attributes and
  level-up rate, since the owner modelled Doomguy's hit points on the Warrior. No lean on biography or the broadsword.
- **Rests on:**
  - Card `work/queue/skillcore/done/09.opus.doomguy-class.md` (owner approved, 2026-12-02): "Hit points per level: the
    same as the Warrior. No advantages or disadvantages." Nothing about attributes, biography, backstory or starting
    items.
  - The manager's note on the same card: "Open owner question ... Keep that for now and note it; do not decide it."
  - Run notes `work/notes/20261202-232148.md`: the Warrior's index (16) is used only because classic per-class data
    (biography files, backstory, starting items) is indexed by class. That was an engineering fallback, not a design.
  - Inference for the weak lean: the owner picked the Warrior as the template for one number, so the Warrior's other
    numbers are the nearest fit. That is common sense, not a settled fact.
- **Challenge:**
  - Could "Warrior's hit points" settle the rest? No. The owner named one field. Extending it to attributes, story text
    and a starting sword stretches the wording.
  - Is it a minor detail? No. Starting attributes, the biography questions and a starting broadsword are all things
    the player sees, and class identity is the owner's design.
  - Deferred? No. It is a data choice on one class, with no architecture or ripple effects.
  - Kept as Not determined. It goes to the owner.
- **Topic-file check:** the Doomguy card rules (skills, Warrior HP, no advantages) are only in the card and
  `manual.md`; no `gamedesign/` topic file holds class rules. Flagged.
