# Material tint (F14) prototypes

Phase 1 work for the runtime weapon material tint. See `work/notes/20261206-material-tint-runtime.md`.

- `material_tint_F14.py`: the reference tint. The C++ port must match it pixel for pixel.
- `survey.py`: lists every DRLA weapon's sprites from the extracted PK3s and writes `survey.json`.
- `pyref.py GUN MATERIAL OUTDIR [--crop]`: runs the reference on one gun and writes `LUMP.in.rgba`, `LUMP.ref.rgba` and
  `list.txt` to OUTDIR (keep OUTDIR outside the repo: it is derived from game data).
- `tint_f14.cpp`: straight C++ port with a harness: `tint_f14 DIR MATERIAL [threads] [reps]` prints times and the diff.
- `tint_fused.cpp`: fastest exact port so far (fused passes, colour memo, persistent pool harness). Build with
  `cl /std:c++20 /O2 /EHsc /arch:AVX2 tint_fused.cpp` from a VS x64 prompt.
