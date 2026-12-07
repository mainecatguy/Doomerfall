# Weapon material tint F14 in the game: Phase 1 investigation (2026-12-06)

Goal: guns made of a Daggerfall material show it (owner approved tint F14). This phase is investigation and design
only. No game code is written until the owner picks a design.

Reference algorithm: `material_tint_F14.py` (numpy + Pillow) in the side-session notes folder
`local_d655d389-...`. Prototypes from this phase are in the shared notes folder
`local_479c6f06-.../material-tint-phase1/`:
- `tint_f14.cpp`: a standalone C++ port with a timing and diff harness.
- `pyref.py`: runs the Python reference on one gun and writes raw RGBA.
- `survey.py`: counts DRLA and DRLAX weapon frames.

None of these are in the repo.

## Measured

### The C++ port matches the reference exactly

Tested with `tint_f14.exe DIR MAT 16 3` against `pyref.py` output on 7 guns, 7 materials, and 311 sprites: BFG
Adamantium, Laser Rifle Daedric, Minigun Ebony, Pistol Orcish, Storm Uzi Elven, Nanomachic Mithril, and Uzi Silver.
**0 of 2.41 M opaque pixels differ.** The maximum channel difference is 0.

The port is a straight line-by-line port in doubles (`cl /O2`, no tuning).

### Cropping to the bounding box changes nothing

On the Uzi, 52 of 52 frames are identical when cropped. Cropping makes the work 3.8 times smaller, because DRLA's
first-person canvases are mostly empty. The tinted texture is stored cropped, with adjusted offsets.

### Speed

Measured on this machine (16 threads) at about 320 to 480 ns per pixel on one thread, roughly 10 times faster than
the Python reference.

| Set | Sprites | Pixels | 1 thread | 16 threads |
|---|---|---|---|---|
| One pickup sprite (BFG, 61×36) | 1 | 2.2 k | 0.9 ms | – |
| Pistol, all frames | 11 | 59 k | 25 ms | 5 ms |
| Minigun, all frames | 15 | 174 k | 74 ms | 16 ms |
| BFG 9000, all frames | 16 | 187 k | 90 ms | 13 ms |
| Laser Rifle, all frames | 20 | 244 k | 109 ms | 19 ms |
| Storm Uzi (largest frame set) | 75 | 1.81 M | 617 ms | 92 ms |
| Nanomachic (most frames, 121) | 122 | 1.63 M | 620 ms | 66 ms |

- Python reference: 0.7 s for the BFG, 4.8 s for the Storm Uzi.
- An sRGB lookup table plus AVX2 gained only about 5%. The cost is in the window passes and labelling, which a
  profiling pass could speed up. That is not measured.

### Where the time went, and the faster port

The owner asked where the time goes (`tint_fast.cpp`, same folder). A stage-timed build of the straight port showed
no single hot spot on the Storm Uzi:

| Stage | Share |
|---|---|
| Colour in | 15% |
| Masks | 9% |
| Shadow + feather | 20% |
| Tone + median class | 19% |
| Smooth surfaces | 3% |
| Material colour | 17% |
| Output | 17% |

The waste was generic:
- every step ran on every pixel, including transparent ones (57% of the Storm Uzi's box);
- each repeated colour was converted again;
- percentiles re-sorted a copy each time;
- the shadow passes ran even with nothing to do;
- `pow` ran per channel for the final byte.

Fixes, all bit-exact:
- convert each distinct colour once;
- compute window passes and material maths only where the result is used;
- separable OR/count passes;
- sort once;
- skip the shadow passes when no pixel qualifies;
- skip the wood blend where its weight is 0;
- lights skip the metal maths;
- an exact threshold table for the sRGB byte, checked against the formula at 1 M points.

Result: **2× faster, and still 0 of 2.41 M pixels differ** from the Python reference on all 7 sets.

| Set | 1 thread (was) | 16 threads | Per frame, median / max |
|---|---|---|---|
| Pistol | 12 ms (25) | 4 ms | 1.0 / 1.7 ms |
| BFG 9000 | 50 ms (90) | 12 ms | 3.8 / 4.0 ms |
| Laser Rifle | 55 ms (109) | 13 ms | 2.8 / 3.5 ms |
| Storm Uzi (worst) | 314 ms (617) | 54 ms | 4.4 / 11.7 ms |
| Nanomachic (121 frames) | 290 ms (620) | 36 ms | 1.9 / 7.9 ms |

#### Second pass: fused steps (`tint_fused.cpp`)

The tint is a chain of per-pixel steps cut by barriers: the two region labellings, the neighbourhood passes, the
percentiles and Otsu split, the smooth-surface union, and the brightness mean. Per-pixel steps between two barriers now
run as one loop over the opaque pixels only. The 3×3 and 5×5 metal means share one sweep, each summed in numpy's
order. The feather passes are skipped when there is no wood core, and buffers are reused per thread.

The arithmetic is unchanged: **still 0 of 2.41 M pixels differ** on all 7 sets.

The harness now uses a persistent pool, as the game would. Starting new threads per run had made the multi-thread
times look worse than they are. This machine is a Ryzen 7 9800X3D (8 cores, 16 threads).

| Set | 1 thread: straight → pass 1 → fused | 8-thread pool | Per frame, median / max |
|---|---|---|---|
| Pistol | 25 → 12 → 7 ms | 1.6 ms | 0.6 / 1.0 ms |
| BFG 9000 | 90 → 50 → 35 ms | 5.7 ms | 2.8 / 3.0 ms |
| Laser Rifle | 109 → 55 → 36 ms | 5.8 ms | 1.9 / 2.1 ms |
| Storm Uzi (worst) | 617 → 314 → 196 ms | 36 ms (16 threads: 35) | 2.8 / 5.9 ms |
| Nanomachic | 620 → 290 → 199 ms | 35 ms | 1.3 / 4.6 ms |

The Storm Uzi on 8 threads (36 ms against an ideal of about 25) is limited by the allocations still left in the
labelling and window helpers, which share the heap lock. A Phase 2 version would preallocate them too.

**Frames are independent.** `tint()` uses only one image, so the unit of work can be one frame rather than one gun.

About 60% of the work (colour in through the smooth surfaces) does not depend on the material. Two materials of one
sprite could share it, but that does not help a first conversion.

The remaining cost per opaque pixel is about 15 exact libm calls (cbrt, atan2, hypot, pow, cos and sin) plus the
3×3 and 5×5 windows. Faster approximate maths would change bits, so it was not used.

### Sprite survey (DRLA 1.1.5 + DRLAX 1.2b)

A regex scan of the DECORATE states, so it is approximate. It includes muzzle-flash and overlay frames.

- 220 guns with first-person states, 4,051 frames.
- Frames per gun: median 15, p90 29, max 121.
- Pixels per gun (bounding box): median 0.14 M, p90 0.39 M, max 1.81 M (Storm Uzi).
- All guns × 1 material = 44.6 M pixels.
- Pickups: 1 or 2 sprites per gun. Median 768 pixels, max 6,655.
- Unique weapon sprite PNGs total 32.5 MB on disk.
- 67 weapon sprites are TEXTURES composites (`textures.wpn`, e.g. flipped patches).

### Memory per tinted set (RGBA8)

| Item | CPU copy | GPU |
|---|---|---|
| One floor pickup sprite | median 3 KB | about the same, plus about 33% if mipmapped |
| One gun × material, first-person frames | median 0.56 MB, p90 1.56 MB, max 7.2 MB | plus about 33% with mipmaps (estimate) |
| Every gun × every material | 1.4 GB | – |

Every gun × every material would only be resident under option (a), and only if everything were loaded.

### UZDoom limits

- `TexMan.Textures` is a `TArray` indexed by an int `FTextureID`. There is no practical count limit.
- Entries cannot be removed, but `FGameTexture::CleanHardwareData` frees the GPU copy, and `ReplaceTexture` reuses a
  slot. `dd_weather.cpp` already does this for the sky.
- Runtime textures from pixel buffers are an established pattern here: `dd_dftextures.cpp` (`DDBillboardTexture`),
  `dd_faces.cpp`, and `dd_weather.cpp`.
- The GPU upload is lazy, on first draw.
- The largest weapon frame is 480×240, far under any maximum texture size.
- The hardware renderer is the default (`vid_preferbackend`). The software renderer would need its own two hooks
  (`r_sprite.cpp`, `r_playersprite.cpp`). This is not proposed.

### Bridge latency

Earlier runs measured the round trip:
- 7.5 to 13 ms (`20261122-220421.md`);
- replies within one or two tics (`20261124-120622-qa-bot.md`).

## How a gun gets its material today

- **Gun dropped from Daggerfall's inventory.** It carries a `DoomerfallGunMaterial` token (material + 1) on the
  pickup (`DoomerfallDoomItems.cs:572`, `DoomerfallGuns.zs:363`). Doom knows the material at spawn.
- **Gun dropped by a monster** (DRLA's drop helper, under the seeded loot RNG in `dd_lootrng.cpp`).
  - It gets a lasting floor id (`ddLootId`) at spawn, but **Doom never learns its material**.
  - Daggerfall rolls it from (class, floor id, area level) when asked:
    - `FloorGunLabel` for the look label;
    - `OnTake` at the take.
  - Both use `RollMaterial(FloorSeed(cls, id))`.
  - The label asks only when the player looks at the gun (`dd_look.cpp AskGun`). Until Daggerfall answers, and until
    it has the class's art, the label shows Doom's own name.
  - **This is the "Iron/unknown for a moment"**: on the Doom side the material does not exist until someone asks.
- **Equipped gun** (hotkey or inventory, `DoomerfallHotkeys.DrawGun`). The equip sends `EquipState` lines
  (enchantments and stored state) but **no material line**. Doom's held weapon does not know its material today.
- **Daggerfall inventory icon.** Daggerfall asks Doom for the class's art (`DFB_KIND_DOOM_ITEM_ART_REQUEST`). Doom
  sends the pickup sprite's pixels (`dd_items.cpp SendArt`). Daggerfall caches it per class
  (`DoomerfallDoomItems.OnArt`). The same picture feeds the hotkey HUD.

## Designs

All three need the same engine work, because one gun's frames are used by every material:
- a render-time lookup from (original texture, material) to the tinted texture, in `hw_sprites.cpp` for a pickup and
  in `hw_weapon.cpp` for the player's weapon sprite;
- the material known on the pickup and on the held gun.

Swapping in other sprite names through DECORATE would mean copying every state of every gun 8 times, which is not
workable. So the designs differ only in **where the tinted pixels come from**.

### (a) Pre-convert everything into a pack

- **Speed:** zero cost at run time.
- **Disk:** about 260 MB extra, estimated as 8 × 32.5 MB of PNG.
- **Startup:** UZDoom indexes about 30,000 more lumps.
- **Build:** a converter tool has to render TEXTURES composites and keep grAb offsets.
- **Distribution:** the output is derived from DRLA, so per `AGENTS.md` it is never committed. Each install would
  generate it locally.
- **Mod compatibility:** every weapon mod, DRLA update, or texture pack needs re-conversion, and stale packs fail
  silently. This is the owner's concern, and it is real.

### (b) Convert on demand at run time, cached in memory

- **Speed:** measured above. A pickup takes about 1 ms. A gun's first-person set takes 13 to 19 ms with threads, or
  90 ms on one thread. The worst gun takes 92 ms.
- **Memory:** only what is in use.
- **Disk:** nothing.
- **Mod compatibility:** any mod's sprites are tinted as Doom has composed them, because the engine's own bitmap is
  read (TEXTURES composites, PNG or Doom patch, and texture packs all work).
- **Risk:** converting a first-person set at the moment of a switch could take several tics on a slow machine.

### (c) Recommended: runtime with prefetch (b plus knowing ahead)

- **Floor pickups:** convert the pickup sprite on demand, synchronously, in about 1 ms. A slaughter map's worth of
  drops is a few MB.
- **First-person frames are needed only for guns the player owns.** Daggerfall knows that list:
  - It tells Doom which (class, material) pairs to prefetch: at load, and when a gun enters the inventory.
  - A background worker converts them, so switching rarely waits. (Superseded: one worker thread, see "Chosen mechanism".)
  - If a switch beats the prefetch, the weapon sprite stays hidden until its set is ready. That is a few tics at
    worst, and it is never untinted.
- **Chosen mechanism (engineering call, owner asked for one, 2026-12-06): conversion is a texture load.**
  - UZDoom already loads textures lazily and synchronously.
    - `VkHardwareTexture::GetImage` calls `CreateTexBuffer`, which ends in `GetBgraBitmap`, on first draw, on the
      render path. The GL path does the same.
    - `hw_precache.cpp` does it at map load for actors present.
    - A PNG in a PK3 is decoded at exactly that point today.
  - Each tinted sprite is registered at once as a `DDTintTexture`, an `FTexture` with the source's cropped size and
    offsets. Its `GetBgraBitmap` returns the converted pixels. If its (gun, material) set is not done yet, it moves
    the set to the front of the worker's queue and blocks until the worker finishes it.
  - So equipping, the raise, Daggerfall's inventory icon (`SendArt` reads the bitmap), and map-load precache all wait
    in the place a slow disk read would. No special equip logic is needed.
  - A gun picked up and never equipped never waits at all.
  - **Floor items never wait. They are hidden instead.** A gun pickup is not drawn, labelled or usable until:
    1. its material is known (bridge reply);
    2. its floor sprite is converted.

    Its first-person set keeps converting on the worker. This keeps big monster packs dying in combat free of
    hitches.
  - **Threading is kept simple (owner, 2026-12-06): one background worker thread** with a plain FIFO queue of
    (gun, material) sets, guarded by one mutex and one condition variable. There is no pool and no conversion on the
    calling thread. The only extra operation is "move this set to the front, then wait for it".
    - On one worker the Storm Uzi takes about 0.2 s idle, and likely 0.3 to 0.6 s in a real paired run. The owner
      accepts that as a GUI block. Most guns are far smaller (median bbox 0.14 Mpx against the Storm Uzi's 1.81).
    - A pool needs owner approval, backed by numbers. The notes below on pools and cache are kept only as the
      measurement record.
  - The multi-thread numbers above are a best case:
    - an idle machine;
    - 8 free cores;
    - a 96 MB L3 (9800X3D) that holds every worker's buffers. The current scratch is about 320 B per pixel in doubles,
      or about 8 MB for a 24 k pixel frame.
    - On a common CPU with 16 to 32 MB of L3, 8 workers would spill to RAM.

    The 4-thread pooled Storm Uzi was 57 ms on this machine. Phase 2 must measure under a real paired run and shrink
    the per-pixel scratch.
- **Owner rules (2026-12-06):**
  - **A drop starts the conversion.**
    - When a gun appears on the floor, a worker thread starts converting it at once.
    - The floor sprite comes first, then the first-person set, so it is normally done before the player can reach it.
  - **Pickup blocks until done.** If the player picks up a gun whose set is still converting, the game loop waits
    until it is finished. The worst case on this machine is a Storm Uzi picked up at once: about 36 ms, about one tic.
  - **Convert once ever: a disk cache.**
    - Tinted sets are kept in a cache folder on the user's drive, never in the repo, because they are derived from
      DRLA.
    - Each entry is keyed by a hash of the source sprite's pixels and offsets, plus the material and the tint
      version. A mod or texture pack that changes a sprite therefore misses the cache and is converted again. This
      avoids the staleness problem of option (a) with no checklist.
    - Proposed storage: zlib-compressed RGBA (UZDoom already links zlib).
      - Hashing a 24 k pixel sprite is about 10 µs (estimate); decompression is well under a millisecond.
      - Everything × every material would be at most 1.4 GB raw, likely about 250 MB compressed (estimate). In
        practice only the guns the player meets are stored.
- **Whole sets only (owner, 2026-12-06):**
  - A (gun, material) set is shown only when every one of its sprites is converted, never partly.
  - The game thread never converts.
  - If a switch beats the prefetch, the raise waits for the complete set: 4 to 12 ms for most guns, 54 ms for the
    Storm Uzi (16 threads, this machine). With the chosen single worker, about 0.2 s idle for the Storm Uzi.
  - An earlier idea, converting a sprite on first draw or showing a gun while its other sprites were still
    converting, was rejected: it would be glitchy and would stall the game thread.
- **Inventory icon:** the art request carries the material. Doom tints the pickup sprite before sending it, and
  Daggerfall caches per (class, material).
- **Eviction:** reference-counted by "in inventory or on the floor in a loaded area". A set is freed with
  `CleanHardwareData` and its slot reused, keeping the last few released sets for a quick re-equip. A typical
  loadout (about 10 guns) is about 6 MB CPU + 8 MB GPU, and the worst case is about 170 MB. An LRU is not needed.
- **Persistent disk cache:** not proposed. It would save milliseconds and bring back the staleness problem of (a).

## Drop timing: proposed fix

Doom asks for the material when the gun appears, not when someone looks at it:

1. When a gun pickup with a lasting floor id and no `DoomerfallGunMaterial` appears (a monster drop, or an
   area-record restore of an older save), Doom marks it pending:
   - it is not drawn;
   - it gets no look label;
   - Use does not take it.

   Doom then sends a new `GUN_MATERIAL` query (request, id, class).
2. Daggerfall answers with the same `RollMaterial(FloorSeed(cls, id))` that the label and take use, so the three can
   never disagree. Daggerfall still owns the roll. Porting the roll and Unity's RNG to C++ would break that, so it is
   rejected.
3. Doom gives the pickup a `DoomerfallGunMaterial` token. From then on it is a carried material, like an inventory
   drop, and it is saved with the area record.
4. Doom tints the pickup sprite (about 1 ms) and shows the gun.

The expected hidden time is 1 to 2 tics (8 to 13 ms round trip measured), during the death animation and the toss.

Side effect: the roll happens at drop time instead of at first look or take. The area level is the same, so the
result is the same unless `WorldLevel.Current` changes while the gun lies there.

## Phase 2 sketch (option c)

- `UZDoom/src/dd_tint.cpp`/`.h` (new): the port, the cache, and one background worker thread with a FIFO queue.
- Small hooks:
  - `hw_sprites.cpp` and `hw_weapon.cpp`: substitute the texture.
  - `dd_items.cpp`: `SendArt` with a material; pending floor guns.
  - `dd_look.cpp`: skip pending guns.
- Bridge: a `GUN_MATERIAL` query and reply, and a prefetch event. The header, bindings, and DLL change.
- Daggerfall:
  - answer the query;
  - add a material line to `EquipState`;
  - send prefetch lists;
  - key the art cache by material.
- Test: a `-ddtinttest` flag that dumps tinted frames and diffs them against `pyref.py` output, kept in its own file.
- Also check the DRLA HUD's `Inventory.Icon` lumps (e.g. `PISTICON`) if any Doomerfall HUD draws them.

## Play-test list (after Phase 2)

- Monster drops never flash untinted.
- Switching between hotkeyed guns of different materials never shows an untinted frame.
- Inventory icons show the material.
