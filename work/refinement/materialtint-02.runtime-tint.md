# Material tint F14 at runtime (Phase 2)

Draft for owner approval. Not in `work/todo.md`.

Tint DRLA guns by their Daggerfall material at runtime, in UZDoom: world pickups, inventory icons, and every
first-person frame. The tinted materials are Silver, Elven, Dwarven, Mithril, Adamantium, Ebony, Orcish and Daedric;
Iron and Steel stay untinted. The output must match `tools/material_tint/material_tint_F14.py` exactly, or within
the tolerance below. The look is decided and must not change.

Owner's words (2026-12-06):
- Runtime conversion, not pre-converted packs.
- A gun's tinted set is shown only when complete, never partly ("showing the gun while some of its frames are
  converting … very glitchy").
- "Converting starts on drop, agree. We need to hide it until the ground item is ready. Then, if a player tries to
  equip a weapon whose conversion didn't finish, we block until its finished."
- "Simple multithreading i.e. background worker is okay. Gui needs to block until worker is done. … the solution must
  not be overcomplicated or have many edge cases."
- "If they look nearly identical, if the difference is completely miniscule, take the speed up."
- "Do the conversions as infrequently as possible, don't do them over and over … keep them in memory at least."
- "Floor sprites always get inserted in front of fpv sprites … we do need to speed this up a little but NOT to this
  extreme … A middle ground between no standards and do everything at once. Maybe a later task to profile this and
  make it better."
- On a lost material reply: the premise "should be impossible, daggerfall is dead and the game should have broken if
  this happens". No disk cache. The tolerances are okay, "but the AI shouldn't try to do crazy performance hacks right
  now we can take a 2nd card to evaluate performance of this and consider doing crazy stuff then."

## Design (settled)

- **One background worker thread**, one mutex and one condition variable. No pool. The game thread never converts.
  The work queue is FIFO, except that floor sprite jobs are always inserted in front of first-person set jobs (a floor
  sprite is about 1 ms; this keeps a kill burst from leaving guns hidden behind other guns' full sets).
- **Conversion is a texture load.** Each tinted sprite is registered when its set is queued, as an `FTexture` with
  the cropped size and adjusted offsets. Its `GetBgraBitmap` returns the converted pixels. If its set is not done,
  it moves the set to the front of the queue and blocks until the worker finishes it, in the place where UZDoom
  already does a lazy texture load (first draw or precache), like a slow disk read. Equip, raise and inventory art
  need no logic of their own.
- **Floor guns are hidden until ready.** A dropped gun is not drawn, labelled or usable until Doom knows its material
  (bridge reply) and its floor sprite is converted. Its first-person set is queued at the same time. The material
  query is sent at spawn; today a monster drop's material exists only lazily in Daggerfall (`RollMaterial(FloorSeed)`).
  Daggerfall rolls it when the query arrives, with the same seed, so the result is the same as today (engineering
  call; the owner left it to us). No timeout or fallback for a missing reply: with Daggerfall running it always
  answers. Without Daggerfall (stock UZDoom) no query is sent and guns show untinted at once.
- **In-memory cache, no disk cache:** a set is converted at most once per game session. It stays in memory after the gun leaves the
  inventory, and across area changes and save loads. Eviction applies only above **256 MB** of converted pixels
  (about 450 median sets, or 35 Storm Uzi sets): evict the least recently drawn set, never one that is equipped, in
  the inventory or on the current map. An evicted set reconverts on need through the same block.

## Speed (a little, not extreme)

Port `tools/material_tint/tint_fused.cpp`, which is exact and already 3× faster than the straight port. One worker on
a free core of this machine today: Pistol 7 ms, BFG 9000 35 ms, Storm Uzi (worst) 196 ms per full set. That is fast
enough for the design: the player waits only if they equip a gun before its set is done.

Target, in-engine, one worker on a free core of this machine: **BFG 9000 full set at most 30 ms, Storm Uzi at most
160 ms.** Easy wins that should reach it:
- no allocation per frame (preallocated per-worker scratch);
- a lookup table for sRGB→linear (exact, since the input is 8-bit).

If those do not reach the target, stop and report the numbers. No performance hacks beyond easy wins like these:
deeper optimisation is a second card ([backlog](../backlog/material-tint-profiling.md)).

Exact output is the default. A speed-up that is not exact may be kept only within this tolerance, compared with
`pyref.py` output per set (owner-approved):
- alpha is identical;
- at least 99.9% of opaque pixels are within 2/255 on every RGB channel;
- the pixels off by more than 2/255 form no 8-connected group larger than 4 pixels. This catches a whole region
  flipping class (metal, wood, light, light/dark split), which would change the look.

Done when:
- A `-ddtinttest` flag (test code in its own file) dumps the tinted frames of the 7 reference sets in
  `work/notes/20261206-material-tint-runtime.md` (BFG Adamantium, Laser Rifle Daedric, Minigun Ebony, Pistol Orcish,
  Storm Uzi Elven, Nanomachic Mithril, Storm Uzi Silver). All 7 show 0 differing pixels against
  `tools/material_tint/pyref.py` output, or are within the tolerance above. If any is not exact, the notes give the
  counts and the path of one reference / new / 16× amplified difference image per set, saved outside the repo
  (derived from game data), for the owner to view.
- The notes report in-engine times for the BFG 9000 and Storm Uzi sets against the target, pass or fail.
- In a paired run:
  - a monster drop of a tinted material appears only once tinted, never flashing untinted;
  - picking it up and equipping it shows the tinted gun with no untinted frame;
  - the inventory icon shows the material;
  - re-equipping the gun after an area change and after a save load does not convert again (log line);
  - Iron and Steel guns are unchanged.
- Stock UZDoom with a standard WAD and no Daggerfall still runs, and DRLA guns stay untinted there.

Context:
- [`work/notes/20261206-material-tint-runtime.md`](../notes/20261206-material-tint-runtime.md) covers measurements,
  how material flows today, UZDoom hook points, and the Phase 2 sketch.
- [`tools/material_tint/`](../../tools/material_tint/README.md) holds the reference, the survey and the prototypes.
- New bridge kinds take the next free range of 10 from `work/orchestrator.md`.
