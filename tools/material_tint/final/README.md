# Material tint: final Python reference (2026-12-07)

The owner reviewed every frame of all 191 DRLA guns and accepted this output. **Owner, 2026-12-07:** the next top-priority task is an **exact port of this Python into UZDoom (C++)**.

Branch `material-tint-f14` (worktree `lockpick-rethink-94150f`) holds the runtime card `work/refinement/materialtint-02.runtime-tint.md`, the notes `work/notes/20261206-material-tint-runtime.md`, and the edited `tools/material_tint/material_tint_F14.py`. The F14 file and the notes are uncommitted. The working copies of the scripts are in `D:\dev\DoomDaggerfall-build\tint-review\scripts\`.

## Port these (the reference method)

| File | Role |
|---|---|
| `material_tint_F14.py` | F14 base tint: the `analyse` masks (metal, wood, lights), the `MT` material table, and the Daedric constants. Final Ebony and Daedric values are halfway lighter (see below). |
| `f14split.py` | F14 split into decide and apply steps. Output is identical to `f14.tint`. |
| `method.py` | The main method: split method for firing frames, glow map, frame alignment and pixel classification, the speck fix, tinted glints, and the gun lists. |
| `nano.py` | Nano converter (ENERGY_HUE teal swap). |
| `run.py` | Per-gun driver: firing/pre-shot frame pairing, which converter each gun uses, and the per-gun flags. |
| `drla.py` | Loads DRLA sprites and parses DECORATE. This is a Python loader; C++ uses the engine's own sprites. |

`harness/` (`fast.py`, `review_all.py`) is review tooling only. `fast.py` caches results and crops frames for speed, and its output is pixel-identical. Do not port it as the method.

## What the method does

- **Normal frames:** F14 tint through f14split.
- **Firing frames:** use the split method by default. The glow map is used for `RLTristarBlaster` only (`GLOW_MAP_GUNS`). `SPLIT_GLOW_MATERIAL = 0`.
- **Pre-shot pairing** (`run.firing_pairs`): use the nearest non-firing frame of the **same 4-char sprite set**, earlier first, then later. Otherwise use the nearest earlier non-firing frame. This fixed the untinted dual-wield firing frames on AntiFreakJackal.
- **Nano guns** use the nano converter. Guns in `GLINT_GUNS` are the exception: they get the full tint first, then the nano teal swap. The Nano Tristar is one of them.
- **Speck fix and tinted glints** apply only to the guns in `method.GLINT_GUNS`. `run.py` sets `SPECK_KEEP` and `TINTED_GLINTS` per gun.
  - **SPECK_KEEP:** white patches (OKLab L > .91) of at most 8 px are fully tinted. Patches of 30 px or more stay as they are, with a linear ramp between 8 and 30. For firing frames, patch size is measured on the pre-shot frame.
  - **TINTED_GLINTS:** a highlight that is kept gets the original L minus .06 (`GLINT_DIM`), chroma .07 (`GLINT_C`), and the gun's median tinted-metal hue, then a gamut clip. Pure white (L ≥ .985) is left alone.
  - These hook into the highlight keep rule (`keep_rule`, `glint_lin`, `speck_factor`), which blends back to the original colour as L goes from .85 to .97.
- **GLINT_GUNS:** RLHighPowerBFG9000, RLBFG9000, RLHighPowerTristarBlaster, RLZeusCannon, RLTriadCannon, RLTristarBlaster, RLCombatTranslocator, RLHeavyPlasmaShotgun, RLEnergysaw, RLLightweaver, RLMIRVLauncher, RLNanoManufactureAmmoTristarBlaster.

## Final colours (F14 `MT`)

- `'Ebony': (.09, .79, 2.02, 305, 292, 275, .038, .30, .50, -.5, 298, .015, 295)`
- `'Daedric': (.08, .69, 1.50, 20, 20, 60, .100, .22, 1.0, -.5, 20, .075, 15)`
- `DK = .25`
- `DC, DS, DR, DL0, DL1, DH0, DH1 = .100, .022, .45, .20, .42, 16, 28`

## Known open issue (not decided by the owner)

The shaded Doomguy hand is classified as wood and gets recoloured, for example on RLShotgun. The hand and wood share palette browns: 24 of the 37 hand-as-wood colours also occur in the lit hand. A rule was proposed: a warm region connected to bright lit skin counts as hand, with a bottom-of-screen backup and a per-gun "no wood" flag as a fallback. The owner has not answered it yet. **The port should match the current Python, including this behaviour, unless the owner decides otherwise.**
