# Falls go twice as far before they hurt (owner, 2026-12-06)

Owner: "Fall distances should be doubled before taking damage across the board."

- The safe fall is now **3 x the player's jump height** (was 1.5 x): 3.6 m at Jumping 0, 5.2 m at 25, 6.2 m at 50
  (Doom's default JumpZ). Past it, 5 HP per metre as before.
- Unchanged: Jumping 75 no fall damage, Slowfall and the outdoor water exemption, standard Doom maps.
- Supersedes the 1.5 x figure in [batch 1](20261127-qa-batch1-owner.md) item 6. Constant: `SafeFallJumps` in `DoomerfallRules.zs`.
