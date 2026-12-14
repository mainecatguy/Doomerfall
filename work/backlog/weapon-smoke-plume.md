# Rising weapon smoke plume (screen effect)

Priority: unknown
Feature: unknown
Section: Late development polish
Summary: later; screen-space smoke from each barrel that trails when barrels spin or the player turns/moves.

**For later** (owner, 2026-12-08). Rendering only; game rules such as heat, materials and smoke looks are separate work.

## What

Thin smoke rising from the gun's barrel or barrels, drawn as a post-process shader before the weapon sprite, so it
sits behind the gun. This is separate from lingering world smoke (`world-gun-smoke.md`).

## Done (test prototype, branch `material-tint-f14`)

- Shader `tools/offgas/pack/shaders/smoke.fp`, `DDSmoke` in GLDEFS (beforebloom).
  - Settings: amount, thickness, source, light, tint, density, sheen.
  - Shot puff: `uPuff`, `uPuffAge`, `uPuffTime`, and `uPuffAdd` for an additive burst behind the flash.
- Samples: `python tools/offgas/shots.py --set smoke|modes|puffs`. Notes are in
  `work/notes/20261208-muzzle-offgassing-research.md`.
- Owner review:
  - The holes were fixed.
  - The six looks (grey, thick white, thin blue, soot, sheen, soot with sheen) "look good".
  - The white patches were GIF colours, now fixed.
  - The smoke amounts are "fine as they are".

## Remaining rendering problems (owner, 2026-12-08)

1. **Several barrels.** One smoke point per frame is wrong. Smoke must rise from each barrel, so a minigun needs about six
   small plumes.
   - Proposed: up to 8 points per frame, packed into a few vec4 uniforms (GLDEFS has no arrays), with one thin plume each.
2. **Finding the points.**
   - Single-barrel guns: probably automatic (the barrel tip, using the flash-layer tool's whole-gun alignment).
   - Multi-barrel and rotating guns: likely hand-placed, because the sprites are too low-resolution to detect barrel tips
     reliably.
   - Idle frames count too, because spinning barrels smoke while idle.
   - The points table is measured from DRLA sprites. The rule against committing game-derived data needs an owner
     ruling: generate it locally, or commit the coordinates.
3. **Rotating barrels and a moving player.** Smoke shouldn't be glued to its source.
   - Proposed: keep a short history (about 1 s) of each point's screen position. Smoke at height h is drawn where its
     source was h ago.
   - Spinning barrels then leave trailing arcs that blend at full spin.
   - Turning (yaw) and pitch shift the history, so the upper smoke stays behind in the world.
   - Walking or strafing leans the plume and streams it toward the bottom of the screen, thinning faster. This is the
     least certain part.
4. **Following the gun.** Read the held weapon's frame and on-screen offset, including bob and recoil, each frame.

## Proposed first step when picked up

A shader test only, not game integration: the history-based plume with a fake six-point rotating source, a turning
camera, and a strafing camera, rendered with `shots.py`. It shows whether turning and moving look right before any work
on finding points.
