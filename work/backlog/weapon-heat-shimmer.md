# Weapon heat and heat shimmer

Priority: unknown
Feature: unknown
Section: Late development polish
Summary: test build with presets made (2026-12-09); waiting on the owner's picks (cap, cooling, max heat), then metal-mask heat sources.

**Status:** backlog. Owner-designed on 2026-12-09. A test build with switchable options was made on 2026-12-09
(see "Built so far"); the owner picks questions 1-3 by playing its presets, then the rest below goes to todo.

## Built so far (2026-12-09, notes `work/notes/20261209-223238.md`)

This is the shipped code, not a prototype; only the .bat presets and the test helper are throwaway.

- **Engine:** postprocess shaders can keep a buffer from frame to frame. In GLDEFS, `Buffer` makes a shader draw
  into its own persistent texture, and `ReadBuffer <sampler> "<shader name>"` reads one, including the shader's own
  last output. The change is in `hw_postprocess.cpp/.h`, `hw_postprocessshader.h` and `gldefs.cpp`, each marked
  `Doomerfall`. It does nothing unless a GLDEFS uses it.
- **Heat model:** `mods/doomerfall/src/zscript/DoomerfallHeat.zs`. Heat is kept per weapon class, and a holstered gun
  keeps cooling. Shots are counted from ammo used. Cap or climb is `dd_heat_cap`, and the cooling ratio is
  `dd_heat_cool`. Max heat per class is `dd_heat_max_<category>`, with per-gun overrides in `dd_heat_overrides`.
- **Heat per shot:** worked out from max heat and the gun's measured sustained ammo rate. The rates live in `HEATRATE`
  tables (`mods/doomerfall/drla-src/HEATRATE.txt` for DRLA, `mods/doomerfall/src/HEATRATE.txt` for stock), written by
  `tools/heat/run.py --calibrate`. Walking DRLA's fire states was tried and was far off (BFG 646 ammo/s, Rocket
  Launcher 17.5/s), because DRLA's states branch on inventory. A state walk is kept only as the fallback for guns not
  in the table.
- **Shimmer:** three passes in `mods/doomerfall/src/GLDEFS.txt` and `shaders/heat_*.fp`. `DDHeatBuffer` keeps heat in
  the air: it rises, spreads and fades, follows view turns, and the gun adds heat along its path, thinned by
  1/sqrt(pixels moved). `DDHeatWarp` bends the world before the weapon is drawn. `DDHeatGun` bends the gun at
  `dd_heat_gun_share` (0.3) after it is drawn. Ripple shift, plume height and share of air follow the card's
  continuous function.

## What remains after the owner picks

1. Set the picked values as the CVARINFO defaults, and delete the presets in the review folder.
2. **Metal-mask heat sources and weapon area** (card, "Shimmer look"). For now the source is the middle 60% of the
   weapon sprite's top edge, and the gun shimmer covers the upper part of the sprite rectangle. Still needed: bake
   per-frame top-metal columns, with the lower-column boost, and the metal-mask weapon area from
   `tools/material_tint`. Pass them to the shaders, for example as a small texture of column heights.
3. **Rate table for every DRLA weapon.** Only the 10 DRLA guns in the presets are measured so far. Run
   `tools/heat/run.py --cycle N --gun <all DRLA weapons> --calibrate mods/doomerfall/drla-src/HEATRATE.txt`.
   DRLA's recharging energy guns (the Nuclear family and others) use no ammo, so they get no heat yet. They need a
   shot signal other than ammo.
4. The view-turn shift of the heat buffer is one frame late, because RenderOverlay runs after the frame's post
   process. Check by play-testing whether fast turns smear the plume. If they do, have the engine pass the view delta.
5. Heat is not saved. A loaded game starts cold. That fits "heat is visual and live".

## What

Each weapon has a heat value. Shots raise it and it falls over time. Heat drives only a heat-shimmer shader on the
weapon and the air above it. It has no gameplay effect for now, apart from a later cook-off tag (see below).

Owner's goal: heat should look good on screen and feel cool. It should appear in very intense firefights, and get more
extreme for weapons where a player would find that believable.

## Heat model (owner)

- **Heat points:** heat is a plain number. It shows nothing up to 50. Above 50, the visible level on the shimmer scale
  is heat − 50; for example 60 heat shows as 10%. Everyday firing never shows; only sustained fire does.
- **Max heat:** one hand-set number per weapon. It is how hot the weapon gets when fired continuously at its best
  sustained rate, counting reload delays, for about 15 seconds.
  - Examples: pistols about 100. The hottest guns go up to about 300.
  - Energy weapons (plasma, lasers, BFG) get hot. Melee weapons have no heat.
- **Heat per shot, from weapon data:** the heat each shot adds is worked out from max heat and the weapon's sustained
  fire rate, which comes from the DRLA definition (fire rate, magazine size and reload time). Only max heat is set by
  hand.
- **Linear sustain:** firing at half the sustained rate levels out at about half the max heat. A pistol fired at half
  rate settles near 50.
- **Suggested model:** each shot adds a fixed amount, and heat drains in proportion to the current heat (Newton
  cooling). This is first-order, so the level-out heat is proportional to the fire rate.
  - Reaching max in about 15 s means a time constant of about 5 s.
  - With the same constant for cooling, a gun at 300 drops below 50 about 9 s after firing stops.
- **Heat is per weapon:** each weapon keeps its own heat and a timestamp. Switching away and back applies the time
  passed, so a holstered gun keeps cooling. Heat is visual and live, so it lives on the Doom side.
- **Cook-off (later, gameplay):** magazine-fed weapons are tagged. At about 200 heat, a weapon with a non-empty
  magazine starts cooking off the rest of it. This is the only gameplay effect, and not part of the first build.

## Shimmer look (decided in the prototype)

- **Heat sources:** in each column of the weapon sprite, the top metal pixel gives off heat, but only if nothing (the
  hand) is above it. The barrel is usually highest, so it leads naturally.
  - Columns that start lower get a boost that makes up half the height gap. This is
    exp(0.5 × drop / length), and never passes the highest column's plume.
- **Heat stays in the air:** a heat buffer is kept from frame to frame. Each frame it rises, spreads a little up and
  down and sideways, and fades. The gun then adds its share where it is now. A moving gun leaves trails instead of
  dragging the plume along.
  - The gun's heat is laid along its whole path since the last frame, thinned by 1/sqrt(pixels moved). A bouncing gun
    leaves weaker heat, never gaps.
- **Over the weapon:** the gun sprite itself shimmers at 30% of the strength. The area is worked out from the metal
  mask only: a sprite pixel with metal above and below it in its column, and left and right in its row. That includes
  non-metal gun parts such as the scope lens, and leaves out the hand.

### The continuous shimmer function

The visible level v runs from 0% to 200% and beyond (a 300-max gun reaches 250%). Shimmer values come from the
breakpoints below by interpolation, with smooth joins so changes in heat show no kinks.

| v | ripple shift (px at 720p) | height (rise length, weapon px) | share of air shimmering |
|---|---|---|---|
| 0% | 1.3 | 4 | 0 |
| 10% | 1.3 | 4 | 1/3 |
| 20% | 1.3 | 7.2 | 2/3 |
| 30% | 1.3 | 10.8 | all |
| 50% | 1.4 | 18 | all |
| 70% | 1.6 | 25.2 | all |
| 100% | 2.0 | 36 | all |
| 150% | 2.36 | 54 | all |
| 200% | 2.68 | 72 | all |

- **Height:** rise length = 36 × v, at least 4.
- **Ripple shift:** set by the owner for 30–100%, measured for 150% and 200%. The shift must scale with screen
  resolution; at 1440p use double the pixels.
- **Below 30%:** each ripple keeps its full size (about the smallest the eye notices). The fade comes from a shorter
  plume and drifting patches of shimmer that cover v / 30% of the air. This is how faint real heat haze looks.
- **Above 200%:** no breakpoints yet. Extrapolate.

## Engine work this needs

- **A heat texture kept from frame to frame.** UZDoom post-process shaders have no persistent buffer, so this is a
  small engine addition. When the view turns, the stored heat shifts by the change.
- **Two passes:** a `beforebloom` pass warps the world before the weapon is drawn. A second pass after the weapon warps
  the gun sprite at 30%.
- **A metal mask for every weapon sprite frame,** from `tools/material_tint` (`analyse`). The top-edge sources and the
  weapon area are cheap to compute from it (a few running max passes) and can be baked.
- **Heat state per weapon,** plus the per-shot heat worked out from DRLA weapon data.

## Prototype (test only, nothing ships)

- Branch `material-tint-f14`. Offline mock-ups:
  - `tools/offgas/heat_from_metal.py`
  - `tools/offgas/heat_buffer.py`: sets `levels --split`, `over`, `weapon` and `calibrate`, plus `--still`
- In-game shader test: `tools/offgas/pack` (`DDOffgas`, `offgas.fp`), launched with `tools/offgas/shots.py`.
- Notes: `work/notes/20261208-muzzle-offgassing-research.md`, from "Shimmer heat-from-metal" on.
- I measured visibility as the share of pixels that change by more than 16/255 between frames. It matched the owner's
  view of the first scale.

## Open questions for the owner

Answer questions 1–3 by playing the presets in `D:\dev\DoomDaggerfall-loop\review\weapon-heat`. The notes
(`work/notes/20261209-223238.md`) list what each .bat sets and the proposed max heat for each class.

1. **What max heat means.** Is it a hard cap where heat levels out under continuous fire (simplest)? Or is it the heat
   after 15 s, with heat able to climb past it while firing continues? Claude's leaning is a hard cap.
2. **Slower cooling ("maybe").** Should cooling take longer than heating? That makes the shimmer linger after a fight,
   at the cost of one global ratio, for example cooling 2x slower.
3. **Max heat per weapon.** The values for each weapon or weapon class: pistol about 100, top guns about 300; the rest
   are open.
4. **Above 200% visible.** How the look grows above 200% visible: extrapolate, or new breakpoints.
5. **Cook-off.** Exact threshold and behaviour. Gameplay, so for later.
