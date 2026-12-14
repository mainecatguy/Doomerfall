# Does gun drawing memory still grow? (2026-12-14, after the gun memory fix, merge 2e36b708)

Checked by an agent for the Manager. Nothing was built or changed.

**Answer:** nothing grows without a limit: each part has a cap, or is bounded by guns x metals x ammos. But part of it is never freed, and the worst
case is about 1.9 GB of process memory, about 1.0 GB over start-up.

## Never freed (`UZDoom/src/dd_tint.cpp` unless noted)

| What | Grows with | Worst case |
|---|---|---|
| `sets`: each `Set`, its `Entry`s, its registered textures, and `Set::gc` (32 KB, `dd_tint_core.h`). `FreeSet` frees only pixels and the graphics card copy. | Every new gun, metal and ammo | about 215 MB for 8730 sets (cause inferred from the code, not tested) |
| `flashFiles` and `GunPrep::file`: the two cache files' contents | Every gun used; not with metal or ammo | 141.8 MB for all 97 flash guns (size on disk) |
| `thread_local Entry cache[4]` in `dd_tint_core.cpp`: not freed by `FreeScratch` | Fixed | about 60 MB over 14 threads (from the code) |

Capped: pictures at 256 MB (`MemoryCap`, measured peak 263.7), layers and metal analysis at another 256 MB (`PrepCap`, measured peak 255.9). Thread scratch
is freed after 2 s idle.

## Measured

`-ddflashtime switch=<all 97 flash guns>`, 9 looks x 10 ammos, 8730 sets. Process private memory at the end of each look:
854 MB at the start, then 1339, 1724, 1757, 1781, 1808, 1831, 1852, 1868, 1891. After pass 3 it climbs about 22 MB a look until every look has been seen.

Three guns redrawn 25 times: level at about 1128 MB from repeat 9 to 25, so redrawing and freeing the same looks does not leak.

## Not checked

- Graphics card memory. The test never draws. From the code, a firing picture is uploaded as a whole 640x480 texture (about 1.6 MB), but the 256 MB limit
  counts only the cropped picture, so the card could hold far more than the limit.
- Guns lying on the floor.

Logs: `D:\dev\DoomDaggerfall-build\gunleak\runs\full\run.out` and `rep\run.out`.
