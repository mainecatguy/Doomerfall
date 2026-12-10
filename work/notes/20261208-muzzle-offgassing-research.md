# Muzzle off-gassing: research (2026-12-08)

Owner request: weapons give off gas after firing. The strength follows the size of the gun's base flash. It shows as a visual
distortion near the flash. This note covers research only; nothing is built yet.

Related: `tools/flash_layers/` gives each firing frame's flash layer. Its area at 100% is the "base flash" size.

## What it looks like in reality

- Right after a shot, hot propellant gas and smoke leave the muzzle. They rise and curl for about half a second.
- The hot gas bends light, so the world behind it shimmers. The effect grows with how hot the gas is and how much there is.
- With sustained fire the barrel heats up, and a steady shimmer rises above it.

## How UZDoom can do it (checked in the vendored source)

**Option A: screen-space post-process shader (real distortion).**
- A mod declares the shader in GLDEFS: `HardwareShader PostProcess <stage> { Name ... Shader ... Uniform ... }`. ZScript
  turns it on and drives it with `PPShader.SetEnabled` and `PPShader.SetUniform1f/2f/...`
  (`UZDoom/wadsrc/static/zscript/engine/ppshader.zs`).
- The stage decides what gets bent (`UZDoom/src/common/rendering/hwrenderer/postprocessing/hw_postprocess.cpp`, Pass1 and
  Pass2; the weapon draw is in `gl_postprocess.cpp` line 72, between them):
  - `beforebloom` runs before the weapon sprite is drawn, so only the world behind the gun shimmers.
  - `scene` runs after the weapon is drawn, so the muzzle, the flash and the world all shimmer.
- The shader moves each pixel's texture lookup by a small animated noise offset. The offset is masked to a soft area around
  the muzzle point on screen. Uniforms:
  - muzzle position on screen
  - radius
  - strength
  - time
- The muzzle point comes from the flash layer's centre on the 640×480 weapon canvas. It is mapped to the screen with the
  weapon's offset, scale and bob.
- Cost: one full-screen pass with a few texture reads, only while the effect is active. That is well under a millisecond
  on any current GPU.
- Limits:
  - Hardware renderers only. The software renderer has no post-process shaders.
  - The mod must provide the shader, so standard WADs are unaffected.

**Option B: sprite smoke (no real distortion).**
- Add a faint, translucent smoke or heat puff as an extra weapon sprite layer, or spawn small world actors at the muzzle.
- It works in every renderer, but it reads as smoke, not shimmer.

**Option C: both.** The shader gives the shimmer, and a few faint wisps give it body.

## Scaling

- Strength and radius follow the gun's base flash area: the largest flash area across its firing frames at 100%, from
  `decompose_gun`.
- This can be computed once per gun at first equip and kept in memory, like the rest of the flash data.
- Each shot sets the strength to the full value. It then fades over a set time. Optionally, sustained fire builds up
  extra "heat".

## Owner answers (2026-12-08)

1. Do what is optically correct. The gas sits in front of the muzzle and bends light by an angle, so the screen shift is
   the same at any depth. Distant detail shows it more. The gun is between the eye and the gas, so it is not bent: the
   shader runs at `beforebloom`.
2. The ammo multiplier scales it too. Weaker ammo gives less gas and less heat build-up.
3. It will build up over time. The build-up rules come later. For now, the shader takes a variable strength.
4. Ballistic guns only.

## Prototype (2026-12-08)

`tools/offgas/`: test pack and capture script. Nothing here is in the mod.
- `pack/shaders/offgas.fp` and `pack/GLDEFS.txt`: shader `DDOffgas`. Uniforms:
  - `uStrength`: 0 is off, 1 is the reference strength, not capped.
  - `uRadius`
  - `uMuzzle`
  - `uMaxShift`: the shift at strength 1 is 0.4% of the screen height.
  - The engine supplies `InputTime`.
- `pack/zscript/OffgasTest.zs`: test driver; sets the uniforms from `dd_offgas_*` cvars every tic.
- `shots.py`: renders Doom II MAP01 at each strength on the hidden desktop. Writes a GIF of the plume area and a stills
  sheet to `D:\dev\DoomDaggerfall-build\offgas`.
- First set: strengths 0, .25, .5, 1, 2 and 4. The pistol stays unbent and the world behind the plume shimmers.
- Owner review of the first set:
  - Even .25 was already strong. Past that, it only looks like the distortion playing faster, and past 1 it is far too
    much.
  - Weak gas should stay close to the muzzle and fade sooner.
- Second set, strengths 0, .1, .25, .5, .75 and 1:
  - The plume height now follows strength. At 1280×720 the plume top is 46 px above the muzzle at .1 and 270 px at 1.
  - The largest shift is now 1 px at strength 1 (`uMaxShift` .0014). The first set was 2.9 px.
  - Shifts under about half a pixel do not show, so the shift has a floor of 60% of the strength-1 value. Weak gas is
    mainly a smaller plume rather than a fainter one.
  - At 720p, .1 is barely visible. At higher resolutions the same share of the screen height is more pixels, so it shows
    more.

## Smoke (2026-12-08)

Owner direction:
- Smoke is part of the shader.
- It can appear at high heat.
- Each ballistic gun needs smoke source points for every frame, including idle frames, because a rotating barrel smokes
  while idle.
- Settings: amount, thickness, source point, light level, and maybe tint. Tint is undecided; the shader supports it at no
  cost.

Plan for the source points:
- Find the muzzle from the fire frames.
- Follow it to every other frame with the existing whole-gun alignment. A spinning barrel cluster keeps its outline, and
  its smoke rises as one diffuse plume.
- Frames that don't align are flagged for review and get points from a hand-placed file.
- Not built yet.

Prototype: `tools/offgas/pack/shaders/smoke.fp`, shader `DDSmoke`.
- It runs at `beforebloom`, before the shimmer. The gun covers the base of the plume, and the shimmer bends the smoke.
- Uniforms:
  - `uAmount`: sets density and plume height; height stops growing at 1.5.
  - `uThickness`: width at the source.
  - `uSource`
  - `uLight`: the smoke is lit by the room and does not glow.
  - `uTint`: neutral grey by default.
  - `uDensity`
- `python tools/offgas/shots.py --set smoke` renders these runs, 40 frames each, 2 tics apart:
  - amounts 0, .25, .5 and 1
  - amount 1 with shimmer .5
  - amount 1 in a dark room (light .25)
  - amount 1 with double thickness
- The output goes to `D:\dev\DoomDaggerfall-build\offgas-smoke`. `--set shimmer` gives the shimmer samples again.

### Smoke review 1 and modes (2026-12-08)

Owner review of the first smoke set:
- The plume had big holes.
- The owner asked whether to add puff sprites, and whether a search for references would help.
- The owner wants a few smoke modes to mix with weapon materials: dark smoke, and smoke with a sheen.

Changes:
- **No holes.** The noise now only varies a filled core, where before it cut the plume off at a threshold. Domain
  warping gives curling folds, and the edges still break into wisps.
- **Modes from three settings:**
  - `uTint`: colour, lit by the room.
  - `uDensity`: soot is a dark tint at high density, so it covers what is behind it instead of lightening it.
  - `uSheen`: oily thin-film colour bands on the folds.
- `python tools/offgas/shots.py --set modes` renders six looks at amount 1:
  - grey
  - thick white (black powder)
  - thin blue-grey (smokeless)
  - soot
  - grey with sheen
  - soot with sheen
- Which material gets which mode is the owner's call, for later.

### Smoke review 2 and shot puffs (2026-12-08)

- **The owner saw flat white patches in the thick white smoke.**
  - They came from the GIF, not the shader. The PNG frames have no smoke pixel above 200. Each GIF frame picked its own
    256 colours.
  - `shots.py` now writes GIFs with one palette shared by all frames and no dithering. It also writes a lossless
    animated PNG (`<name>.apng.png`).
- **Repeated frames.** Many screenshots repeat the frame before, because the game renders slowly on the hidden desktop.
  The GIF merges repeats, so the motion runs at the real speed but steps. The frame rate is now uncapped, which helped a
  little.
- **Shot puffs** (owner: subtle):
  - A short burst at the muzzle on each shot. It swells, rises, fades over `uPuffTime` (0.6 s) and hands over to the
    plume.
  - The game sets `uPuffAge`, the time since the shot. `uPuff` sets the strength.
  - `--set puffs` renders five runs, with a shot every 1.2 s:
    - puff alone
    - puff over a grey plume
    - puff over a white plume
    - puff over soot
    - a stronger puff
  - The subtle puff peaks at about 19 of 255 brightness levels, and the strong one at about 53.

### World smoke sprites and the additive firing puff (2026-12-08)

The owner meant puffs as world sprites, lingering smoke like Schism's, and also subtle. The shader puff is kept as a
small additive burst on firing, behind the flash.

- **Firing puff:**
  - `uPuffAdd` 1 makes the shader puff additive: a faint burst that catches light.
  - The flash and gun are drawn after the `beforebloom` pass, so the puff is always behind the flash.
- **World smoke:**
  - Schism uses `ShotSmoke`: an additive `SMOK` sprite at alpha 0.06 that drifts and fades slowly.
  - Ours is the test actor `DDGunSmoke` (`pack/zscript/WorldSmokeTest.zs`). Each shot spawns 4 puffs just past the muzzle.
    The shot's push dies quickly, then the smoke rises slowly, swells, turns and fades over `dd_wsmoke_life` (3 s).
  - Settings:
    - `dd_wsmoke`: alpha
    - `dd_wsmoke_style`: 0 translucent, 1 additive, 2 subtractive (dark, soot-like)
  - The sprites `DSMKA0`-`DSMKD0` are our own procedural art (`make_puff_sprites.py`), so no Schism art is needed.
- **Samples:** `--set world` renders seven runs:
  - faint .08
  - soft .14
  - additive .07
  - dark (subtractive) .10
  - with the shader plume
  - the additive firing puff alone
  - world puffs together with the firing puff
- **Not decided yet:**
  - How many puffs per shot, and a cap on live puffs (a cap matters for a chaingun).
  - Whether world smoke takes the gun's smoke mode (tint).

### World smoke build-up and the distance view (2026-12-08)

The owner wanted to see the smoke from a distance. They also suggested that smoke builds up over time: very small at
first, growing if you keep firing in the same place.

- **Build-up (`dd_wsmoke_build` 1):**
  - Each shot within 48 units of the last one adds `dd_wsmoke_step` (0.08) to the build-up. It drains at 0.15 per
    second, and moving away resets it.
  - The build-up sets:
    - puffs per shot: 1 to 4
    - size: 0.3x to 1.2x
    - density: 0.35x to 1x
    - lifetime: 0.5x to 2x of `dd_wsmoke_life` (4 s, so up to 8 s)
  - These numbers are test values. The real rules (heat, the gun, ammo) are the owner's design, for later.
- **Test script:** fire for 5 s from tic 70, then back away 160 units over 2 s (`dd_wsmoke_fire`, `dd_wsmoke_back`).
- **Samples:** `--set build` renders the whole screen at half size:
  - rifle rate (4 shots/s)
  - slow rate (1.7 shots/s)
  - soot (subtractive)
  - additive
- **Measured against a run with no smoke:**
  - From 160 units back, the cloud is a patch about 140 px across at 1280x720, with up to about 70 levels of change.
  - It rises and is gone about 7 s after the last shot.
  - Up close, inside your own cloud, a full build-up gets quite bright.

### World smoke review: too subtle (2026-12-08)

Owner: "too subtle", "nearly invisible and nearly immediately disappears".

Changes:
- Each puff now holds its density and thins out only over the second half of its life (smoothstep). Before, it faded
  linearly from the start.
- Life is 14 s at a full build-up, and 0.4x of that at the start.
- Swelling slows with age, to about 3x in all.
- Rising and drift are slower.

Samples (`--set build`, 140 frames):
- medium .22 (rifle rate)
- strong .35 (rifle rate)
- slow fire .22
- soot .2

Measured against a run with no smoke:
- **medium:** from 160 units back, the cloud changes the image by up to about 140 levels. It lingers about 10 s after
  the last shot.
- **slow fire:** builds almost nothing. At 1.7 shots/s the drain (0.15/s) is larger than the 0.08 added per shot.
- **soot (subtractive):** up close it is a near-black blob with reddish edges, too harsh.

### Shimmer: heat rises from the metal (2026-12-08)

The owner's heuristic, offered as an idea: heat rises from the gun's metal; we have the metal map; the heat origin is the
flash centroid; metal further from the origin may give slightly less heat.

Offline mock-up: `tools/offgas/heat_from_metal.py --bg WORLD.png --set guns|strength|falloff`.
- Inputs:
  - The world frame is a game screenshot with `r_drawplayersprites 0`.
  - The metal mask comes from `material_tint_F14.analyse` on the gun's rest frame.
  - The origin is the centroid of the first firing frame's flash mask (`flash_layers.decompose_gun`).
- Heat source is metal times the falloff from the origin:
  - none
  - gentle: down to 50% at 80 sprite px
  - steep: exp(-d/30)
- Rise: carried upward row by row, with a little sideways spread and a decay. The length is 6 + 30 x strength sprite
  rows.
- The world is shifted by drifting noise, using the approved shimmer rule (1 px at strength 1 at 720p, 60% floor). The
  gun is drawn on top.
- Samples:
  - four guns (pistol, combat shotgun, battle rifle, minigun) at .5 gentle
  - the shotgun at .25, .5 and 1
  - the shotgun with each falloff at .5
  - `_heat.png` shows the field in red, with the origin as a cyan ring
- In the shader this becomes a heat texture per weapon frame (or per gun plus an offset), sampled below each pixel. That
  is the same rise, done on the GPU.

### Shimmer heat-from-metal, review 1 (2026-12-08)

Owner: "too minor", so try the 50% falloff with double the effect. A gun with no metal takes its heat from the front of
the gun. Then: the sides have too little heat and the centroid too much, so make it more even (keep the falloff idea).

Changes:
- `MAX_SHIFT` is doubled to 2 px at strength 1 (720p).
- No metal (under 30 px): the heat comes from the gun's pixels within 24 sprite px of the origin, fading with distance.
  `--set front` forces this on the pistol and shotgun to show it.
- New `even` falloff: down to 75% at 80 sprite px. The risen field is flattened by smoothstep(.12, .7), so thin side
  edges come up near full, the centre is capped, and faint tails are cut.
  - A first try with a power of 0.6 lifted the faint tails and put a haze over most of the screen.
  - smoothstep(.03, .6) made the plume about 60% taller.
- `--set even`: four guns at .5, with the old gentle falloff for comparison.

### Shimmer heat-from-metal, review 2: heat from the whole gun (2026-12-08)

Owner: keep the barrel hottest, but more heat should rise from the other parts of the gun and its metal. Work on heat
maps first, for a few weapons, before more shimmer renders.

- New `body` model (`--set body --maps-only`, six guns: pistol, combat shotgun, double shotgun, battle rifle, sniper
  rifle, minigun):
  - The source is metal x (0.55 + 0.45 exp(-d/25)): every metal pixel is warm and the barrel end is hottest.
  - The field is the larger of two things: the hottest source below, or a running sum where each hot part passed over
    adds `BODY_GAIN` (.04), soft-capped. It is then flattened with smoothstep(.12, .7), as in `even`.
  - A first try with only the running sum (gain .12) piled the heat into one tall column over the middle of the gun.
- Each heat map has two panels: the heat sources on the gun (a ramp from dark red through orange and yellow to white,
  keeping a little of the gun's shading), and the rising field in red over the world.

### Shimmer: top-edge heat and a persistent heat buffer (2026-12-08)

Owner:
- Heat rises fairly evenly from the topmost point of the weapon in each column. The barrel is almost always highest, so
  it leads naturally. (Unclear part: "maybe we would stick to just wood for that".)
- The heat rises over time. When the weapon moves, heat already in the air must not be disturbed; the gun only adds its
  share where it is now.

Metal count (all guns, rest frame of the first firing pair): 214 guns, none under 30 metal px. So no gun needs the
front-of-gun rule today.

`tools/offgas/heat_buffer.py --bg WORLD.png` is an offline heat-map animation over 3 s:
- The gun walks with bob for 1.5 s, stands still, and kicks back on three shots.
- The buffer is in weapon space. Each frame it moves up 1.2 px, spreads sideways a little and fades (1/e over 21 px).
  The top-edge sources at the gun's current position are then maxed in.
- Variants:
  - `buffer_metal`
  - `buffer_wood`: for the combat shotgun and minigun, the top edge is identical; no wood is on top.
  - `glued`: the field is rebuilt around the gun every frame, for comparison.
- Result: the bob leaves wavy trails in the air and recoil leaves a short gap that rises away. Glued rides rigidly with
  the gun.
- In the game this needs a heat texture kept from frame to frame and read back each frame, which is a small engine
  addition (UZDoom post-process shaders have no persistent buffer). Turning would shift it by the view change. The same
  mechanism fits the smoke-trail motion problem (`work/backlog/weapon-smoke-plume.md`).

### Shimmer heat buffer, review 1: edge boost, overheat, heat over the weapon, smoothing (2026-12-08)

Owner asked for four things:
- More travel for the lower side edges, but never above the top.
- 50% more rise at max heat (an overheating minigun).
- The effect over the weapon at 30%.
- Smoothing so a bouncing gun leaves weaker heat, not empty gaps.

`heat_buffer.py --set edge|smooth`:
- **Edge boost:** a column whose top is `drop` px below the highest gets a source of exp(edge * drop / length). Heat
  fades as exp(-rise/length), so that plume reaches edge * drop higher. edge = .5 makes up half the gap. With
  edge <= 1 it never passes the highest plume.
- **Overheat:** length 54 px, which is 1.5x the strength-1 length (36).
- **Over the weapon (heat map only):** 30% of the larger of the metal's own heat and the heat passing over it.
- **Smoothing:**
  - Each frame the heat also spreads up and down by .12, so older heat is smoother.
  - The gun's heat is laid along its whole path since the last frame, thinned by 1/sqrt(steps moved).
  - Result: no gaps; the bob bands fade into weaker heat.
- **Open:** a shimmer over the weapon may read as the sprite wobbling. It needs a shimmer render to judge. In the game
  it would need a second pass after the weapon is drawn, because the current shader runs before it.

### Shimmer over the gun: none vs flat 30% vs top-weighted (2026-12-08)

`heat_buffer.py --set over` renders the shimmer at overheat strength (1.5, about 3 px max shift) for the minigun and
the combat shotgun. It includes the smoothed buffer with the edge boost.
- **The gun sprite is warped by a weight map, as a second pass would do in the game:**
  - `none`
  - `flat30`: 30% on every gun pixel.
  - `top`: 55% at each column's top outline, fading to 0 over the upper third of the gun's height.
- **Each version has a full GIF and a 3x zoom of the barrel.**
- **I predicted wrongly** that 30% (about 0.9 px) would be invisible. With bilinear sampling, a sub-pixel shift visibly
  softens and ripples the edges of the sprite's large pixels.
  - flat30 changes about 9000 zoomed pixels per frame on either gun, over the whole body including the grip end, so the
    gun reads as slightly smeared.
  - top changes about 6000 (minigun) to 8500 (shotgun). It ripples the top outline and barrel more strongly and keeps
    the lower body crisp.
- **Taste:** judging these is the owner's call.
- **Untested:** nearest-neighbour sampling of the gun, which would give whole-pixel jitter instead of a smear.

### Shimmer: anchored on the metal, not the hand (2026-12-08)

Owner: flat 30% over the gun is good, but heat rose from the hand. Use the metal mask we already have, with no new
mask, and keep it fast.
- The metal mask was already right; the hand is not metal. There were three causes:
  - Metal under the fingers (the minigun's handle bar, pistol bits in the fist) gave off heat from behind the hand.
  - The edge boost made those low columns the strongest.
  - The flat 30% covered the whole sprite, hand included.
- **Fixes, both from the metal mask only:**
  - **Heat sources:** a column gives off heat only if its top metal pixel is also its topmost sprite pixel, so nothing
    is above it. The edge boost is measured among those columns.
  - **Weapon area for the 30% fill:** a sprite pixel with metal above and below it in its column and left and right in
    its row. This is four running max passes. It fills non-metal parts inside the gun (the scope lens, slots) and leaves
    out the hand.
- I tried a skin-colour hand mask first and dropped it at the owner's request. The metal-only rule gives nearly the
  same split on all six test guns.
- `heat_buffer.py --set weapon --still` renders before and after at overheat for the minigun, pistol and shotgun.

### Shimmer heat levels preview (2026-12-09)

Owner: preview the metal-anchored shimmer (flat 30% over the weapon) at heat 30, 50, 70, 100, 150 and 200%. A
weapon-heat attribute card (rises when fired, falls over time, drives only this shader) comes after the preview.

`heat_buffer.py --set levels` renders the minigun and combat shotgun with the gun still and the plume built up.

| heat | rise length (weapon px) | max shift (screen px, 720p) |
|---|---|---|
| 30% | 15 | 0.6 |
| 50% | 21 | 1.0 |
| 70% | 27 | 1.4 |
| 100% | 36 | 2.0 |
| 150% | 54 | 3.0 |
| 200% | 72 | 4.0 |

- **Rise length:** 6 + 30h below 100%, 36h above it, so 150% is the earlier overheat look (+50% rise).
- **Shift:** grows in proportion to heat.
- Both mappings are my choice and open to change.

### Shimmer heat levels: as the eye sees, then height and strength split (2026-12-09)

- **Owner, on the first preview:** 70% was barely visible and 100% very prominent. Heat level should be "as the eye
  sees", with 0% meaning nothing visible.
  - **Plain average:** the mean brightness change was nearly linear, with 70% at 67% of 100%. That does not match what
    the eye sees.
  - **Noticeable pixels:** the share of pixels changing by more than 16/255 between frames gave 70% at 43% of 100%. That
    matches the owner's view, so it is the visibility measure (`--set calibrate`).
  - **First fix (`--perceived`):** a table from perceived heat to the old internal heat.
- **Owner, on that:** low levels rose too high, and should be a little more visible.
  - **Fix (`--set levels --split`):** height and strength are now separate.
    - Rise length is 36 x heat, at least 8 weapon px.
    - The shift is found by bisection so that visibility = heat^0.8 of 100% below 100%, and = heat above it.
  - **Result:** 30% = length 10.8, shift 1.36 px; 50% = 18, 1.61; 70% = 25, 1.80; 100% = 36, 1.99; 150% = 54, 2.36;
    200% = 72, 2.68.
  - Above 100% the height carries most of the extra visibility, so the shift grows slowly. The table is in
    `SPLIT_AMP`.

### Shimmer below 30%: patchy fade instead of a cutoff (2026-12-09)

- **Owner-set shift:** 30% = 1.3, 50% = 1.4, 70% = 1.6, 100% = 2.0. 150% and 200% stay as measured (2.36, 2.68).
- **Owner's question:** is shimmer vanishing below about 1.3 px realistic?
  - There is a real visibility limit, but for each ripple, not a cutoff of the whole effect.
  - Faint real heat haze gets shorter, patchier and rarer, while each ripple stays about as distinct.
- **Below 30% (`split_cover`, `patch_gate`):**
  - The shift stays 1.3 and the height stays 36 x heat (at least 4 weapon px).
  - The share of the air that shimmers is heat / 0.3: drifting, rising pockets from a noise threshold, so 1/3 at 10%,
    2/3 at 20%, all at 30%, none at 0%.
- **Preview:** `--set levels --split --no-zoom --only 0 0.1 0.2 0.3`.
