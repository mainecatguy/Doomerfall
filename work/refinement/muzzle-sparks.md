# Muzzle sparks from flash attach points (prototype)

Priority: unknown
Feature: unknown

**Priority:** not approved; refine very soon (owner, 2026-12-09). **Model:** opus. Build goes back to the flash-layers session (branch
`material-tint-f14`).

Some ammo (for example silver) makes its gun throw sparks. The sparks are small world particles, not pixels in the
flash sprite: a shot lasts one or two frames, so sprite sparks vanish at once and read as noise (tried and dropped
2026-12-09, `tools/flash_layers/ammo_fx.py` `sparks`).

Owner (2026-12-09): unsure whether it will look cool or silly, so this is a prototype.

## What to build

- The flash converter (`tools/flash_layers`) defines spark attach points per firing frame: places on the flash's outer
  edge. Ammo can resize the flash (elvish 65%, steel 110%), and the points move with the resized edge.
- Particles spawn from those points. Starting ideas: a few pale sparks per shot, world-space, falling under gravity,
  gone in about 0.2–0.4 s; capped on fast full-auto guns; must not read as bullet-impact sparks.
- Possible reuse: the world-smoke prototype's per-shot muzzle spawner (`DDGunSmoke`, `DDWorldSmokeTest` in
  `tools/offgas/pack/zscript/WorldSmokeTest.zs`).

Done when:
- The owner can fire a silver-ammo gun in game and see the sparks, with a launch argument or preset to turn them off
  and to try at least one other count or lifetime.
- The notes say what was built and where, for the owner to judge.

Context: `tools/flash_layers/README.md`, `tools/flash_layers/ammo_fx.py`.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
