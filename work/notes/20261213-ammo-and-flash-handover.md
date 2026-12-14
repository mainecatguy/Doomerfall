# Handover: ammo types and muzzle flashes

From the flash-layers session to the Product Owner, 2026-12-13. Everything is on branch `material-tint-f14` (worktree
`.claude/worktrees/lockpick-rethink-94150f`) and not on `integration` yet.

Owner (2026-12-13):

> okay hand over your work to product owner give him whatever he needs to draft cards including your own drafts to get this into the code. specifically we need to:
>
> * Rework materials code to be compatible with this flash code (it largely isn't right now)
> * Implement this new custom flashes code.
> * Implement the custom ammo types and damages we discussed.
> * What else ?
>
> We generally want this work in individual units

Later the same day, on the first flash card:

> Split one way to split a firing frame into more parts: (1) Port it to the engine in a branch without merging, ensure while doing so it's refactored to be clean and readable. (2) Audit cleanliness and readability of the code. Then, apply relatively simple performance optimizations and measure worst cases, such as the storm pistol or whatever. (3) identify precalculations that need to be made in order for this to be performant. Specifically, we're probably going to have to cache the step that calcuates the way the pre-shot barrel aligns with the barrel during the shot. When we last measured this, this was like a 90% of the performance. (4) If remaining performance problems exist, which lets be real they probably will, meaning it takes less than 20 msec to render the worst case, we need to parallelize this to the GPU unless the agent believes that parallelizing the computations using GPU (it needs to work generically with a general graphics driver btw) isn't going to work at making it this fast. All this work needs to happen in a way where effectively we're quietly redrawing the gun based on equipped ammo and weapon material in a way which quietly intercepts attempts to read data, which is how it currently works in the C++ code.

## Draft cards

All in `work/refinement/`. None is approved. The two groups don't depend on each other and can run side by side. The owner set the four
`gunflash` parts on 2026-12-13. They replace the three earlier drafts: one splitter, splitter in game, ammo flashes in game.

| Card | Gives | After |
|---|---|---|
| `gunflash-01-port-to-engine.md` | Splitter, gun colours and ammo flashes in the engine, on a branch | branch merged |
| `gunflash-02-audit-and-simple-speedups.md` | Readability audit, simple speed-ups, worst-case times | gunflash-01 |
| `gunflash-03-precalculate.md` | Cached alignment and whatever else is worth it | gunflash-02 |
| `gunflash-04-gpu.md` | Per-pixel work on the GPU, only if still 20 ms or more | gunflash-03 |
| `ammotypes-01-groundwork.md` | Shots know their ammo. Steel bullets, Silver, Mithril | |
| `ammotypes-02-shells.md` | Slugs, fine buck, sand | 01 |
| `ammotypes-03-bullets.md` | Gemini, small gauge, black powder | 01 |
| `ammotypes-04-effects.md` | Piercing, bleeding, burning, bursting | 02, 03 |
| `ammotypes-05-sounds-and-recoil.md` | Sounds, Dwemer recoil | 01 |
| `ammotypes-06-hit-effects.md` | Hit effects, Silver's copied into our mod | 02, 03 |
| `ammotypes-07-names-and-text.md` | Names, item text, manual | 02 to 04 |

## Source files

- `work/notes/20261213-ammo-types-owner-words.md`: the owner's words on all of this, in order. It was the single draft card before the split.
- `work/notes/20261213-ammo-types-proposal.md`: every number, look, sound and item text. **(owner)** marks what the owner set.
- `tools/flash_layers/README.md`: how the flash code works. `tools/flash_layers/ammo_fx.py` holds the looks and the tags on single guns.
- Review page: http://localhost:8793/next/ (files in `D:\dev\DoomDaggerfall-build\ammo-flash\viewer\next`). It contains game art, so it stays
  out of the repo.

## The `gunflash` parts: speed facts and how to read them

- **What 20 ms covers (owner, 2026-12-13):** "yes, 20ms for everything, the idea is really that we should be able to change ammo and get the gun
  redrawn accordingly without it in memory without stuttering". So it is all of the worst gun's frames, with nothing of that gun in memory. The
  disk cache is allowed, since the owner asked for precalculation.
- **Reading the pictures counts, and is over 20 ms by itself.** The Storm Uzi's took about 70 ms on the game thread
  (`work/notes/20261206-191052.md`). A faster colouring step doesn't help that, so `gunflash-03` covers it.
- **Merging:** the owner said part 1 is not merged. The session's reading is that all four parts stay on one branch until the speed is settled.
- **Worst gun today:** the Storm Uzi, 78 frames. The BFG 9000 has 19 and the Pistol 13. Times for one material, one worker, in the engine
  (`work/notes/20261208-141947.md`):

| Gun | Nothing cached | Disk cache | All in memory |
|---|---|---|---|
| Storm Uzi | 590-606 ms | 233-240 ms | 76-171 ms |
| BFG 9000 | 144-161 ms | 86 ms | 22-35 ms |
| Pistol | 29-31 ms | 16 ms | 3-5 ms |

- **The alignment is already cached in today's tint.** It was about 21 of 32 ms per firing frame before that (`work/notes/20261208-023638.md`). The
  new splitter aligns differently, so it needs its own entry, but its search is also far smaller: 625 whole-gun shifts and no blocks.
- **So the alignment alone won't reach 20 ms.** With it cached, the Storm Uzi still takes 76 to 171 ms. Most of its frames are normal frames, where
  the time goes into colouring pixels. That part suits the GPU.
- **Changing ammo touches only the firing frames,** so a reload should cost much less than equipping.
- **Exactness:** the CPU version can match Python pixel for pixel, and has so far. Different graphics cards round differently, so a GPU version
  can't promise that. Hence question 6.

## Why the gun colours need rework

- **Two different splitters.** The game's tint (`UZDoom/src/dd_tint_core.cpp`) decides for itself which pixels are gun and which are flame, by
  moving small blocks of the pre-shot frame. The flash code moves the whole gun at once. They disagree at the edges, and the block method was
  dropped from the flash code because it bent barrels near the muzzle.
- **The game's tint returns one finished picture.** The flame stays as DRLA drew it and is already mixed into the gun, so there is nothing
  left to resize or recolour.
- **Light on the gun.** The ammo changes the light its flash throws on the metal, so the gun colour has to be worked out with that light apart.
- **One picture per gun and material.** The game keeps frames by gun and material. With ammo there are ten flashes for each.
- `gun_metal.py` already joins the two in Python, but it uses only the base tint and the owner has seen it only on Ebony.
- Changing this changes coloured firing frames the owner approved on 2026-12-07. That is why `gunflash-01` makes a review page.

## What the owner has settled, and what is still open

**Settled in the talk on 2026-12-13.** The owner saw the full damage table for shells and bullets, changed some values over several rounds, last
Adamantium's, and went on to sounds. So every damage total in the proposal is one "we discussed", including rows without **(owner)**. The slug accuracy
rule was shown with its figures, after the owner asked for it, and drew no objection. The owner then reviewed the flash sizes and colours on every gun
and only asked for the changes now in the tools.

**Still open.** The cards named here can't go to todo until these are answered:

| # | Question | Card | Session's leaning |
|---|---|---|---|
| 1 | How long does Daedric's fire trail last, and how much does it hurt? Nothing has been proposed yet | ammotypes-04 | none |
| 2 | Adamantium's second enemy: full damage or 65%? The owner said 65%, then "it's true +1 pen on both as well" | ammotypes-04 | full damage, as the proposal has it |
| 3 | The sound table, and Dwemer's recoil of about 2 degrees: shown or written down, never answered | ammotypes-05 | start with them and let the owner judge by ear |
| 4 | Black Powder's heavy dark smoke: in or out? | ammotypes-06 | out for now; smoke has its own backlog items |
| 5 | The item text | ammotypes-07 | as written |
| 6 | May a GPU picture differ from the CPU one by a rounding step, too little to see? | gunflash-04 | yes, at most 1 of 255 per colour channel |

Two looks are on trial and can be judged in the game: how much brighter Daedric's edge is, and Judge of the Dead's third frame.

## What else

- **Merge the branch first.** The gunflash cards need these tools on `integration`. A trial merge conflicts only in four backlog files:
  `drla-gun-casings`, `weapon-heat-shimmer`, `weapon-smoke-plume` and `world-gun-smoke`. Two older edits in the worktree, to
  `tools/material_tint/material_tint_F14.py` and `work/notes/20261206-material-tint-runtime.md`, are uncommitted and not this session's.
  Ebony and Daedric on the review page use them. `tools/material_tint/final` already has the same final colours.
- **Silver's enemy bonus** (`silver-ammo-enemy-bonus.md`): the card also gives Daedric the bonus. Daedric has since been set to 150% plus
  150% burn, so ask whether it still gets it.
- **Quiet Moonstone and Mithril** (`work/backlog/elven-ammo-quiet.md`): the item text promises it, and the ammo tiers it waited on are built.
- **Energy and rocket drawbacks** (`energy-and-rocket-ammo-penalties.md`): cells and rockets keep today's bonuses until it is settled.
- **Muzzle sparks** (`muzzle-sparks.md`): the owner said "okay so no sparks" on 2026-12-13. Ask whether the card is dropped.
- **`work/backlog/tint-prefetch.md`** is on hold for this rebuild. It can come back after the `gunflash` cards, which add more to prepare.
- **`gamedesign/damage.md`** says the ammo bonuses "are still being decided". It needs the new rules once the owner approves.

## Facts that save a worker time

- `Tiers[].bonus` in `DoomerfallAmmoTiers.cs` is one bonus per material, shared by all four ammo types. Shells and bullets now differ.
- That bonus follows the gun in hand, not the shot. `DoomerfallShotTag` (`DoomerfallShots.zs`) already travels with projectiles and can carry the
  ammo.
- `ModifyPellets` and `ModifySpread` already exist as hooks, but `ModifySpread` only returns a factor. The slug and sand rules need the gun's
  spread in degrees. DRLA fires all barrels of the Double and Quad Shotguns in one call, so the pellet hook can't see barrels.
- Already built: burning (`DoomerfallBurn.zs`), penetration (`DoomerfallAutomatics.zs`) and Pistols 100's fragments (`DoomerfallPistols.zs`).
  Bleeding is new.
- If Daedric uses the same burn as Energy Weapons, plasma at Energy Weapons 50 and up can set it off as an explosion.
- A metre is 30 Doom units (`DoomerfallRules.UnitsPerMetre`).
- The tint's disk cache is allowed (owner, 2026-12-08, `materialtint` 06), so the flash's splitting can use it too.
