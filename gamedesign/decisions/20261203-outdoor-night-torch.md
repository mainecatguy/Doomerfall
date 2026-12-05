# 2026-12-03: Player torch outdoors at night?

Source: `work/questions/20261203-outdoor-night-torch.md` (run 20261128-021156-r1/r2-lightparity; notes
`work/notes/20261128-021156.md`).

**Verdict: Leans** (downgraded from Follows clearly in the challenge, under the standard rules).

**Answer.** Probably add the torch outdoors at night, as Daggerfall Unity does: `EnablePlayerTorch` turns it on when
city lights are on, and it is the same white light, about 6 m, already used in dungeons.

**Rests on.**
- Owner 2026-11-27, batch 4: "darken dungeons to match Daggerfall Unity". The torch was added in dungeons to meet that
  match.
- Owner, batch 4, items 29-30: outdoor sprites and monsters take Daggerfall's flat daylight like the ground. As built,
  only the base light changes and dynamic lights still add on top, so a torch does not conflict with that rule.
- `gamedesign.md` Aesthetics row: "Environments ... look like Daggerfall."
- Inference: both lighting rulings aim at matching Daggerfall Unity's look, and the torch only adds light, so combat
  visibility does not get worse.

**Challenge.**
- *Stretched reading:* the dungeon ruling was about dungeons, and items 29-30 were about base light. Neither says
  anything about outdoor nights. The Aesthetics row is general wording. No quotable fact strikes "dungeons only", so
  this is not Follows clearly. Downgraded to Leans.
- *Feel:* a light pool around the player at night is something the player sees. That is another reason it is not a
  minor detail.
- *Deferred?* No. It is a setting and a dynamic light already built.

**Flag.** Batch 4's lighting rulings are in no topic file (no lighting topic file exists).

**Unsure.** Whether the owner wants outdoor nights darker, without a torch, for mood.
