## 2026-12-03: Inpulsa's Broken Heart chain generations [skills][explosives]

Question (`work/questions/20261203-inpulsa-chain-generations.md`): each chained blast is built at half the one before
(25%, 12.5%, 6.25% of max HP). Keep halving, or should every generation deal 25%?

- **Verdict:** Leans (answer pass said Follows clearly; downgraded in the challenge).
- **Answer:** Probably keep halving: the first blast is exactly 25% of the monster's max HP with no bonuses, and each
  later generation is half the one before. The owner should confirm, because a later answer of his can be read the
  other way.
- **Rests on:**
  - Card `work/queue/skillperks/done/03.opus.explosives.md`, which "holds the full owner rules": enemies "explode for
    about 25% of their maximum health around them, chaining, each generation at half effect, never damaging the
    player."
  - Owner Q&A item 13 (`work/notes/20261127-owner-answers.md`), asked under "Other bonuses" (whether chain blasts get
    the Explosives bonus): "Inpulsa's always explodes for exactly 25% of the monsters HP without other bonuses."
    ([batch 2](20261127-qa-batch2-owner.md))
  - Inference: item 13 answered a question about bonuses, so its likely purpose is "no bonuses, and exactly rather than
    about 25%". It did not mention generations. The specific halving rule is more specific than that answer.
- **Challenge:**
  - Against Follows clearly: "always ... exactly 25%" is an absolute statement made later than the card, and it can
    fairly be read as every blast. The note taker who wrote the question read it that way. Two owner statements conflict
    on a reasonable reading, so the halving rule is not unambiguously settled, and item 13 is not plainly off-topic
    either. That rules out Follows clearly.
  - Minor? No. Every generation at 25% makes pack clearing much stronger, a visible balance change.
  - Deferred? No. Both options are one number in an existing perk; the per-tic blast queue bounds the cost either way.
  - Downgraded to Leans (keep halving). It goes to the owner as a one-line confirm.
- **Topic-file check:** the Explosives perk rules live in the card and `work/backlog/skills-in-doom.md`, not in a
  `gamedesign/` topic file. Flagged.
