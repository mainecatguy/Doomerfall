# 2026-12-03: Repairing enchanted guns

Source: `work/questions/20261203-enchanted-gun-repairs.md` (run 20261201-172523-r1-gunenchantments).

**Verdict: Leans** (kept after challenge). The owner sees it before anything relies on it.

**Answer.** Probably (b): smiths repair enchanted guns, and Daggerfall's rule for other enchanted items stays as it is
(`AllowMagicRepairs` keeps Daggerfall Unity's default and stays the player's setting). Option (c), keeping Daggerfall's
rule for guns too, is struck.

**Rests on.**
- Owner, 2026-11-27, in the gun enchantment card (`work/queue/gunenchantments/done/01.opus.gun-enchantments.md`): "I
  want very little wear on the enchantments." The owner-approved card's balance table has a row "Dungeons between
  repairs (about 12 min of combat each)": about 13 for a steel gun, about 9 to 13 for ebony and daedric guns. The card
  treats guns as repaired that often.
- Built behavior (`work/notes/20261201-172523.md`): a gun at condition 0 is broken and its enchantments stop until it
  is repaired. With `AllowMagicRepairs` off, smiths never repair an enchanted gun.
- Inference for striking (c): under (c), an enchanted gun loses its enchantments for good after about 9 to 14 dungeons
  (only the Repairs Objects enchantment could fix it). That is the opposite of "very little wear", and it contradicts
  the approved card's "between repairs".
- Inference for the lean toward (b): pillar "Daggerfall ... owns the game rules". Gun wear is Doomerfall's own new rate,
  not Daggerfall's. (b) changes only the case the new rate created and leaves Daggerfall's rule for its own items.

**Challenge.**
- *(a) versus (b) is a real difference:* with (a), enchanted armor and jewellery also become repairable at smiths,
  which the player can see. No quotable fact strikes (a), since `AllowMagicRepairs` is Daggerfall Unity's own option.
  So this cannot be Follows clearly. Kept at Leans.
- *Is (c) really struck?* One could say the card's table only measured wear and did not promise smith repairs. But
  "very little wear" plus a planned repair interval only makes sense if repair is possible. The strike holds.
- *Deferred?* No. It is one rule switch, with no new system and no architecture.
- *Economy:* the repair price follows Daggerfall's smith formula from the gun's value. That is not invented here.

**Flag.** The owner's "very little wear on the enchantments" is only in the card and the decision files, not in a
topic file.

**Unsure.** Whether the owner would rather turn on `AllowMagicRepairs` for every item, for simplicity.
