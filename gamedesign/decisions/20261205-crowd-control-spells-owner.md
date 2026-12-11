## 2026-12-05: Crowd-control spells on enemies (owner)

Replaces the rejected points-budget proposal (`work/notes/20261204-enemy-spell-effects-proposal.md`). Full design:
`work/notes/20261205-enemy-spell-effects-fun-proposal.md`. Card draft: `work/refinement/magic-06-spells-on-enemies.md`.

- **Fun first:** the proposal "as the AI proposed them were severely overbalanced". Make them cheaper and fun, with a
  big payoff, since characters who focus on magic compromise their offense and defense.
- **The rule:** no points budget ("very unintuitive"). Each spell is "X enemies for Y seconds within Z radius". Every
  one is an area spell and hits the nearest X.
- **Sliders:** X, Y and Z are spellmaker sliders (base + plus per N levels).
- **Radius:** a cheap parameter, but not free.
- **Spammable:** it must be possible to make really cheap (fractional magicka) crowd-control spells that are decent and
  spammable.
- **Big spells get discounts:** enemies and seconds both scale down past 10. Going from 30 to 60 enemies shouldn't
  double the cost, since often there aren't 60 enemies.
- **Paralyze** is the most problematic, so cut it a little but leave it good.
- **Approved cost formula:**
  - `E' = Enemies if <= 10, else 10 x sqrt(Enemies/10)`; same for seconds (`S'`).
  - `Paralyze magicka = ((E' x S')^1.25 / 160 + 0.02 x Radius) x (1 - Skill/200)`.
  - The approved price table is in the card.
- **Multipliers:** Silence (Ranged Attack Suppression) costs 1/2 of Paralyze, Pacify 1/3, Charm 3/4.
