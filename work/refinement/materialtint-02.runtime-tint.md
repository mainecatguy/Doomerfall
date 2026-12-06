# Material tint F14 at runtime (Phase 2)

Draft for owner approval. Not in `work/todo.md`.

Tint DRLA guns by their Daggerfall material at runtime, in UZDoom: world pickups, inventory icons, and every
first-person frame. The tinted materials are Silver, Elven, Dwarven, Mithril, Adamantium, Ebony, Orcish and Daedric;
Iron and Steel stay untinted. The output must look identical to `tools/material_tint/material_tint_F14.py`, within
the tolerance below. The look is decided and must not change.

Owner's words (2026-12-06):
- Runtime conversion, not pre-converted packs.
- A gun's tinted set is shown only when complete, never partly ("showing the gun while some of its frames are
  converting … very glitchy").
- "Converting starts on drop, agree. We need to hide it until the ground item is ready. Then, if a player tries to
  equip a weapon whose conversion didn't finish, we block until its finished."
- "Simple multithreading i.e. background worker is okay. Gui needs to block until worker is done. … the solution must
  not be overcomplicated or have many edge cases."
- "Speed it up as much as possible … Go ahead and work on that for part of the implementation."
- "If they look nearly identical, if the difference is completely miniscule, take the speed up."
- "Do the conversions as infrequently as possible, don't do them over and over … keep them in memory at least."

## Design (settled)

- **One background worker thread** with a plain FIFO queue of (gun class, material) sets, one mutex and one condition
  variable. No pool. The game thread never converts.
- **Conversion is a texture load.** Each tinted sprite is registered when its set is queued, as an `FTexture` with
  the cropped size and adjusted offsets. Its `GetBgraBitmap` returns the converted pixels. If its set is not done,
  it moves the set to the front of the queue and blocks until the worker finishes it, in the place where UZDoom
  already does a lazy texture load (first draw or precache), like a slow disk read. Equip, raise and inventory art
  need no logic of their own.
- **Floor guns are hidden until ready.** A dropped gun is not drawn, labelled or usable until Doom knows its material
  (bridge reply) and its floor sprite is converted. Its first-person set is queued at the same time. The material
  query is sent at spawn; today a monster drop's material exists only lazily in Daggerfall (`RollMaterial(FloorSeed)`).
- **In-memory cache:** a set is converted at most once per game session. It stays in memory after the gun leaves the
  inventory, and across area changes and save loads. Eviction applies only above **256 MB** of converted pixels
  (about 450 median sets, or 35 Storm Uzi sets): evict the least recently drawn set, never one that is equipped, in
  the inventory or on the current map. An evicted set reconverts on need through the same block.

## Speed work (part of this card)

Start from `tools/material_tint/tint_fused.cpp`, which is exact. One thread on a free core of this machine: Pistol
7 ms, BFG 35 ms, Storm Uzi (worst) 196 ms. Make it as fast as possible. Exact output is not required; the tolerance
below is. Suggestions only:
- lookup tables for sRGB↔linear;
- a fast cbrt, or a LUT for OKLab;
- 32-bit floats and SIMD-friendly summation order;
- fewer full-frame passes and smaller scratch (about 320 B per pixel now);
- no allocation per frame.

**Tolerance (proposed numbers, owner to confirm):** compared with `pyref.py` output, per set:
- alpha is identical;
- at least 99.9% of opaque pixels are within 2/255 on every RGB channel;
- the pixels off by more than 2/255 form no 8-connected group larger than 4 pixels. This catches a whole region
  flipping class (metal, wood, light, light/dark split), which would change the look.

Keep the exact port in `tools/material_tint/` as the check. Over tolerance means slower but closer, not a judgement
call.

**Targets on an imitated slow machine:** the worker is pinned to one core, with a CPU-burning thread pinned to the same
core at the same priority. Measured in-engine, from queue to done:
- a typical gun's full set (BFG 9000, all frames, any tinted material) under **30 ms**;
- the Storm Uzi (Elven) under **150 ms**.

These targets need roughly a 3 to 4× gain over today's free-core numbers, so they may fail. If they fail, report the
numbers and propose a disk cache to the owner. Do not build it.

Done when:
- A `-ddtinttest` flag (test code in its own file) dumps the tinted frames of the 7 reference sets in
  `work/notes/20261206-material-tint-runtime.md` (BFG Adamantium, Laser Rifle Daedric, Minigun Ebony, Pistol Orcish,
  Storm Uzi Elven, Nanomachic Mithril, Storm Uzi Silver). All 7 are within the tolerance above against
  `tools/material_tint/pyref.py` output. The notes give the counts and the path of one reference / new / 16×
  amplified difference image per set, saved outside the repo (derived from game data), for the owner to view.
- The slow-machine timings above are reported for both target sets, pass or fail, along with free-core timings.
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

## Open owner questions (answer before todo)

1. **Daggerfall never answers the material query** for a dropped gun, for example with no bridge or a lost reply.
   Leaning: after 1 s, show it untinted as Iron, which is the untinted look anyway. The other choice is to keep it
   hidden.
2. **When is a monster drop's material fixed?** Today it is rolled when first looked at or taken, from a fixed seed,
   seeded with the current area level, so the result is the same either way unless the area level changes in
   between. Leaning: roll it at drop with the same seed, which changes nothing the
   player can see.
3. **Disk cache.** Earlier the owner said "only convert once ever, store the images in a cache folder". The latest
   direction is in-memory only, with disk only as a fallback if the speed targets fail. Which stands?
