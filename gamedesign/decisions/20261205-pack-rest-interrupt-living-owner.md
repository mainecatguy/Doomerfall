# 2026-12-05: Only herds with a living monster interrupt the player; left packs go back to wandering

**Verdict: Owner decided.** Answers the question from run 20261205-174224 (seen or touched packs vs the herd spot and
the rest-ending encounter).

Owner: "only herds that have one or more living monster should interrupt the player and they should go back to
wandering. Before interrupting the player can't we check if any monster is alive as a last step"

- A pack interrupts the player (ends a rest, raises the encounter) only if at least one of its monsters is alive.
  Check this as the last step, right before interrupting.
- Packs the player has seen or fought go back to wandering with their herd (once the fight is over and they are out of
  sight), instead of staying where Doom's AI left them. Their dead stay dead and their hurt stay hurt.
