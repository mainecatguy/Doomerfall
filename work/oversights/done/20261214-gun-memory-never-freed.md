# Gun drawing memory that is never freed

Priority: medium
Feature: Gun materials
From: notes/20261214-gun-leak-check.md
Closed: 2026-12-14, by 02.opus.gun-memory.md in lane guncache

Part of the gun drawing memory is never freed (`UZDoom/src/dd_tint.cpp` unless noted). The leak check measured whole-process memory: about 1.9 GB with every gun, metal and ammo seen, about 1.0 GB over start-up.
- `sets`: each `Set`, its `Entry`s, its registered textures and `Set::gc`; `FreeSet` frees only pixels and the graphics card copy. About 215 MB for 8730 sets (cause inferred from the code, not tested).
- `thread_local Entry cache[4]` in `dd_tint_core.cpp`, not freed by `FreeScratch`: about 60 MB over 14 threads (from the code).
- Guns lying on the floor were not measured.

Confidence: medium.
