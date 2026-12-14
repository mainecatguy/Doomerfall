# Lingering world gun smoke (world sprites)

Priority: unknown
Feature: unknown
Section: Late development polish
Summary: fairly high (smoke work), after the weapon plume; faint puffs left in the world that build up with sustained fire.

**Priority:** fairly high among the smoke work (owner, 2026-12-08). Comes after the weapon plume, which is being done now.

## What

Faint smoke puffs left in the world by firing, like Schism's `ShotSmoke`. They linger and build up when you keep firing
in one place. This is separate from the rising plume, which is a screen effect on the weapon.

## Prototype (test only, nothing ships)

- Branch `material-tint-f14`, commits 9d1c234f, 293b39cf and 294312d3. Notes:
  `work/notes/20261208-muzzle-offgassing-research.md`, sections "World smoke ...".
- Actor `DDGunSmoke` and spawner `DDWorldSmokeTest` in `tools/offgas/pack/zscript/WorldSmokeTest.zs`.
  - Each shot spawns puffs just past the muzzle. They drift, rise, swell (about 3x), turn slowly, hold their density and
    then fade over the second half of their life.
  - Styles: translucent, additive and subtractive.
- Sprites `DSMKA0`-`DSMKD0` are our own procedural art (`tools/offgas/make_puff_sprites.py`). No Schism art is used.
- Build-up:
  - Each shot within 48 units of the last one adds 0.08. It drains at 0.15 per second, and moving away resets it.
  - The build-up sets puffs per shot (1 to 4), size, density and lifetime (up to 14 s).
- Samples: `python tools/offgas/shots.py --set build`. The test fires for 5 s, then backs the camera off 160 units.

## Owner review so far

- First tuning: "too subtle", "nearly invisible and nearly immediately disappears". It was retuned; medium (.22) is now
  clearly visible from a distance and lingers about 10 s.
- The owner liked the idea of smoke that starts very small and grows if you keep firing in the same place.

## Known problems

- Slow fire (1.7 shots/s) builds almost nothing, because the drain beats the per-shot gain.
- Subtractive soot is too harsh up close: a near-black blob with reddish edges. A dark grey translucent sprite would
  likely be better.
- Up close, while you're still firing, medium and strong become a big bright cloud in front of the gun. A near-camera fade
  may be needed.

## Open questions for the owner

- What drives the build-up: shots, heat, the gun, ammo? (Heat rules are still to come.)
- A cap on live puffs, which matters for chainguns.
- Does world smoke take the gun's smoke mode (grey, white, blue, soot, sheen)?
- Does it interact with Daggerfall weather or wind, and indoors versus outdoors?
