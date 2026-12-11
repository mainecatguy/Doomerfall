# 2026-12-06: A quest leader may overspend its pack's budget

**Verdict: Owner decided.** Answers the questsfull 02 budget questions (run 20261206-000916,
`02.opus.quest-leaders-and-packs.md`).

Owner: "okay, fair. Let the leader overspend if necessary then. It works."

- A quest pack buys its fixed table leader first (the close Doom match for the Daggerfall foe, per the 2026-11-28
  decision; never downgraded), then buys mooks with the points left. If the leader costs more than the whole pack
  budget, it overspends and stands alone with no mooks.
- The overspend stays in that pack: nothing is taken from the request's other packs, and the leader does not come on
  top of the budget.
- The planner's "spent matches pool" check is expected to fail for such a pack; the test should allow a forced quest
  leader's overspend rather than treat it as a bug.
