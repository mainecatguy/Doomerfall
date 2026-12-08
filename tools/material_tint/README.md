# Material tint (F14) prototypes

Phase 1 work for the runtime weapon material tint. See `work/notes/20261206-material-tint-runtime.md`.

- `material_tint_F14.py`: the reference tint. The C++ port must match it pixel for pixel.
- `survey.py`: lists every DRLA weapon's sprites from the extracted PK3s and writes `survey.json`.
- `pyref.py GUN MATERIAL OUTDIR [--crop]`: runs the reference on one gun and writes `LUMP.in.rgba`, `LUMP.ref.rgba` and
  `list.txt` to OUTDIR (keep OUTDIR outside the repo: it is derived from game data).
- `port_ref.py OUTDIR [--only GUNS] [--part I/N]`: reference output of the final method (`final/`) for every DRLA gun,
  frame and tinted material, for the exact check. Slow (minutes per gun): run several `--part`s side by side.
- `port_check.cpp REFDIR [GUN ...]`: the UZDoom core (`dd_tint_core.cpp`) against that reference without the engine.
  The engine check is `uzdoom.exe ... -ddtinttest REFDIR` (exact, writes `<Material>/LUMP.new.rgba`).
- `recolour_check.py REFDIR OUTDIR`: after `-ddtinttest`, one sheet per gun from the engine's output (original and the 8
  materials) and `flagged.txt`: tinted frames with fewer than 5% of opaque (nano guns: teal) pixels changed by more than 4.
- `flag_causes.py REFDIR OUTDIR/flagged.txt`: after `recolour_check.py`, a table of every flagged frame with what the
  original is made of (grey metal, flash, glow, skin, black) and a first guess at the cause. Confirm the guess on the sheets.
- `tint_f14.cpp`: straight C++ port with a harness: `tint_f14 DIR MATERIAL [threads] [reps]` prints times and the diff.
- `tint_fused.cpp`: fastest exact port so far (fused passes, colour memo, persistent pool harness). Build with
  `cl /std:c++20 /O2 /EHsc /arch:AVX2 tint_fused.cpp` from a VS x64 prompt.
