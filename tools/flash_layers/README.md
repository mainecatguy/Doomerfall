# Flash layers (prototype)

Splits each DRLA firing frame into layers, so ammo can change the muzzle flash: a smaller flash for weaker ammo, a larger one
for stronger. Python reference; the game version will be a C++ port.

Start here after a context reset. Everything that touches the flash goes through `decompose.py`. Nothing else re-derives
which pixel is gun and which is flash.

| File | What it does |
|---|---|
| `decompose.py` | **The model.** `decompose(F, P, gun_colours) -> Decomp` with layers gun, glow (signed change), flash and halo. `rebuild()` draws them. `checks()` returns the self-check numbers. `decompose_gun(name)` handles every firing frame of a gun. |
| `recolour.py` | `recolour(d, flash, preset)` turns the flash's colour in OKLab, keeping every pixel's lightness. Turns the flash, the halo and the glow's light (not the gun under it). Presets in `PRESETS`. |
| `colour_sheet.py` | Review sheets, colour x size: `python colour_sheet.py OUTDIR RLCombatShotgun,RLMinigun [--sizes .6,.8,1,1.2,1.5]` |
| `resize.py` | `resize_flash(d, s)` scales the flash about the gun (s < 1 shrinks, s > 1 grows). `band_balance()` is the self-check for evenness. |
| `sheet.py` | Review sheets: pre / fire / gun only / each size. Example: `python sheet.py OUTDIR RLShotgun,RLBattleRifle --sizes .65,.8,1.2` |
| `gun_metal.py` | Draws the gun itself in a Daggerfall metal under any ammo's flash (`ammo_fx.draw(..., metal='Ebony')`), following the approved weapon tint |
| `viewer.py` | **Every ammo on every shell and bullet gun, normal and Ebony, in one page** to mark and note what needs adjusting (`viewer.html` is its template): `python viewer.py OUTDIR [--only A,B]` (about 7 minutes) |
| `check_all.py` | Self-checks on every gun (a few minutes). Example: `python check_all.py OUTDIR [--only A,B]` |
| `sprites.py` | DRLA data: sprite index, DECORATE frame sequences, firing/pre-shot pairs, PNG loading, sheet drawing. |
| `imgops.py` | Colour (sRGB/linear/OKLab L, saturation, hue) and mask helpers. |

Write sheets and check output **outside the repo**, because they contain game art.

## The model (details in `decompose.py`'s docstring)

- **Kind:** a firing frame that draws over at least half of the shifted pre-shot gun is **baked**; otherwise it is an
  **overlay**. Measured on all guns: frames that redraw the gun cover 80–100% of it, flash-only sprites under 25%.
- **Overlay** frame: the firing sprite is only the flash, drawn over the gun.
  - Gun = the pre-shot frame, plus gun parts the sprite redraws (dark or grey gun colours, such as barrel rims).
  - An overlay with almost no vivid flame (under 5%) is all gun parts, such as an ammo belt.
  - Halo = gold flash touching the barrel, only for guns in `Settings.halo_guns`.
  - Flash = the rest.
- **Baked** frame: the gun with the flash painted in.
  - The pre-shot frame is moved by **one whole-gun shift** (recoil, 1–9 px down on the standard guns).
  - Inside its outline, anything the shot changed is **glow**. Glow fades and never resizes.
  - Outside the outline is **flash**, which resizes.
  - Darker pixels that are still plain gun colours are **redrawn parts** (hand pose, spinning barrels) and come from the
    firing frame itself.
- **Redrawn** frame: the pre-shot can't explain it (a recoil pose drawn anew). The frame is its own gun.
- **Pre-shot choice:** each firing frame uses the normal frame of the same sprite set that matches best. If nothing matches
  (overlays), it keeps the sequence's nearest non-firing frame.

## Owner decisions (2026-12-08)

- The glow on the gun only fades with the flash. It is never shrunk ("the glow piece would just have less intensity").
- The flash resizes in proportion: every band keeps its share. The owner liked band balance around 0.95.
- 120% is wanted as well as smaller sizes.
- The gold halo on RLShotgun's barrel is left alone at every size. A special case is acceptable, so it is a named list,
  `Settings.halo_guns`. The general gold rule also caught flame rays on other guns (RLBurstCannonChaingun).
- First pass covers conventional ballistic guns only. Projectile and energy weapons are exempt from ammo flash effects.
- Planned next: off-gassing, a distortion near the flash, scaled to the base flash size.

## Colour (2026-12-09)

- Owner goal: reloading with a different ammo changes the flash's colour and size, so ammo feels meaningful. Ballistic guns only:
  no rockets, energy or nano weapons.
- `recolour.py` turns each flash pixel's OKLab hue so the flash's main hue (chroma-weighted) lands on the target. The spread of
  hues around it (red -> orange -> yellow in DRLA flames) is kept at half its width. Lightness is unchanged, so the white core
  stays white. Out-of-gamut colours lose chroma, keeping hue and lightness.
- Halo: same turn, still never resized. Glow: only the shot's change in a, b is turned, so metal and wood keep their colour.
- The turn is measured on the frame's own flash, so all sizes of one frame turn by the same amount.
- Presets: original, amber (70), green (142), cyan (200), blue (262), violet (305), white (hue kept, chroma x .15).
- Sizes above 100% already worked (120% was an owner request); 150% also looks clean on the sample guns.

## The ten ammos (2026-12-13)

- Recipes: `ammo_fx.AMMO`. Sizes and colours come from `work/notes/20261213-ammo-types-proposal.md`.
  Review sheets: `python ammo_sheet.py OUTDIR RLShotgun,RLPistol --wrap 5`.
- Owner rule: each flash must look like something that could credibly be an explosion. So coloured flashes use the `fire` step: a warm
  yellow-white middle turning to the ammo's hue at the edge. One hue all through (`colour`) read as slime in green and teal. Silver
  keeps `colour`, because it copies the plasma shotgun.
- The light on the gun takes the edge colour, unless the recipe sets its own with a `light` step (Orichalcum: a fixed gold). Retinting only the vivid pixels over the gun left streaks on hands, so that was dropped.
- `ammo_fx.FLASH_LIMITS`: the owner's smallest and biggest flash size for single guns. The gun's sizes are rescaled in a straight line.
  `USE_LIGHT_COLORS`, `COLOURS_OF` and `DRAWN_AS` are the owner's colour tags on single guns. `ammo_fx.recipe` applies them all.
- `ammo_fx.SWAP_FRAME`: a firing frame drawn as another frame of the same gun, moved down by its recoil, for every ammo but Regular.
- `sprites.NOT_SHOTS` (2026-12-14): sprites DRLA marks Bright that are not shots, the Widowmaker's little screen. They are left out of
  the flash work and coloured as plain frames; before, each of its 98 screen pictures was treated as a firing frame (and some ammos
  recoloured its text). The engine's copy is `ddflash::IsNotShot`.
- `decompose.NOT_FLASH`: a hand-drawn outline for a single frame the general rules split wrongly. Use it instead of bending the rules.
  `LIT_GUN` goes with it where the flash's light is painted into the gun: it gives each pixel the pre-shot frame's colour and makes the rest light.
- Adamantium's `lance` step adds a thin jet to the flash. Its place and size depend only on the frame, so a game can work them out once.
- Resizing measures from the visible gun. RLChaingun's flash covers part of its barrels, and measuring from the hidden outline lost its
  white core at every size but 100%.

## Self-checks (`check_all.FLAGS`, `resize.band_balance`)

| Check | Limit | Meaning |
|---|---|---|
| `rebuild_mean` | ≤ 2 | The layers give the firing frame back (mean max-channel error, 0–255). |
| `ghost_share` | ≤ .05 | Flash pixels identical to the gun under them. |
| `dark_share` | ≤ .05 | Dark gun-outline pixels labelled as flash. |
| `redrawn` | ≤ .25 | Share of the frame redrawn. Above this, the pre-shot probably doesn't fit. |
| `band_balance` | — | Per size. 1.0 means the rim, middle and core bands keep the same share; 0 means a band vanished. |

All guns, before the coverage and vivid-flame changes: 1218 frames, 19 flagged (all `dark_share`, mostly energy weapons), 0 errors.

## Tried and dropped

- **Per-12-px-block alignment** (`tools/material_tint` method): bent barrels by up to 15 px, because blocks near the muzzle are
  mostly flame.
- **Peeling a fixed number of px off the flash edge:** thin bands vanished; the combat shotgun lost its white core at 4 px.
- **One shared muzzle point for resizing:** flashes that wrap around the gun shrank behind it.
- **Treating flame painted over the gun as flash:** it should be glow, because it fades rather than shrinks.
- **Choosing the kind by lightness match:** it misread lit whole-gun frames as overlays (RLHighPowerThompson TGUNC0), and small
  sprites that happened to match as baked. Replaced by coverage.
- **A white-hot test for "is this overlay a flash":** brass ammo belts have highlights as bright as a flash core. Replaced by the
  vivid-flame share.

## Cost (for the C++ port)

- **The scripts (2026-12-13):** nearly all the time was the 625-shift search in `align_whole`. It now compares packed colours and gives the
  same shift; guns run in parallel (`sprites.parallel`). Not optimized further, since the C++ port will be.

- **Per firing frame, once.** Pre-shot choice and whole shift: 25×25 shifts × the frame's pixels, a few ms in C++. Plus the layer
  split, which is one pass. Do it when the gun is first equipped. It can be cached
  on disk like the material tint's (owner, 2026-12-08, materialtint 06).
- **Per ammo change.** `resize_map` gives a lookup (destination pixel ← source pixel) that depends only on the gun outline and the
  size. Building it is a nearest-outline search per flash-box pixel (a distance transform in C++, well under 1 ms per frame).
  Applying it is a gather. Cache the map per (frame, size) in memory, because ammo types have fixed sizes.
