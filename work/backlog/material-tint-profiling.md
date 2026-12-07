# Profile and speed up the material tint converter

Waiting on: `materialtint` 02 (runtime tint) being built, and play-testing showing whether equip stalls are noticeable.
The owner (2026-12-06): "we do need to speed this up a little but NOT to this extreme … Maybe a later task to profile
this and make it better."

- Phase 2 only takes easy wins. On one free core of this machine the target is at most 30 ms for the BFG 9000 set and
  at most 160 ms for the Storm Uzi set.
- Set a concrete target with the owner before this goes to todo, for example timings on a single shared core.
- The owner: "we can take a 2nd card to evaluate performance of this and consider doing crazy stuff then." No disk
  cache (owner, 2026-12-06).
- Ideas left over from Phase 1: 32-bit floats and SIMD, a fast cbrt or a LUT for OKLab, fewer full-frame passes, and
  smaller scratch (about 320 B per pixel). Non-exact changes must stay within the tolerance in
  `work/refinement/materialtint-02.runtime-tint.md`.
- Measurements so far: `work/notes/20261206-material-tint-runtime.md`.
