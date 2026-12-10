# Weapon heat and heat shimmer

**Status:** backlog. Owner-designed on 2026-12-09; the open questions below need answers before todo.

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

1. **What max heat means.** Is it a hard cap where heat levels out under continuous fire (simplest)? Or is it the heat
   after 15 s, with heat able to climb past it while firing continues? Claude's leaning is a hard cap.
2. **Slower cooling ("maybe").** Should cooling take longer than heating? That makes the shimmer linger after a fight,
   at the cost of one global ratio, for example cooling 2x slower.
3. **Max heat per weapon.** The values for each weapon or weapon class: pistol about 100, top guns about 300; the rest
   are open.
4. **Above 200% visible.** How the look grows above 200% visible: extrapolate, or new breakpoints.
5. **Cook-off.** Exact threshold and behaviour. Gameplay, so for later.
