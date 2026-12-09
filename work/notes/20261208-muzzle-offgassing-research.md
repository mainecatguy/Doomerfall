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

## Questions for the owner (before building)

1. Which look: true shimmer (A), smoke puffs (B), or both (C)?
2. Should the shimmer bend the gun and the flash too (`scene`), or only the world behind them (`beforebloom`)?
3. Does the ammo multiplier scale the off-gassing too (elven ammo = less gas)? Or only the gun's base flash, as asked?
4. Should sustained fire build up a lasting barrel shimmer, or is each shot independent?
5. Which guns? The flash work's first pass covers conventional ballistic guns only. Energy and projectile weapons are
   exempt.
