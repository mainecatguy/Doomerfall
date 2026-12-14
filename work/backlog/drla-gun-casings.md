# Spent casings from DRLA guns (using Schism's casings)

Priority: unknown
Feature: unknown
Section: Late development polish
Summary: later; eject Schism's brass and shells from DRLA ballistic guns, capped on the floor.

Owner (2026-12-08): the guns should eject spent casings and shells onto the ground, including DRLA weapons while DRLA
is loaded. Maybe rocket or energy-cell housings too. Pass to the Product Owner for later.

## What exists (checked 2026-12-08)

- **Schism** (`GameMods/ExtractedData/Schism_097D/Actors/Effects/Casing.txt`) has a full casing system:
  - Casing types:
    - `EmptyBrass`, `HeavyEmptyBrass`, `PistolCasing`, `EnemyMinigunBrass` and `DeagleCasing`
    - `ShotgunCasing`, plus a frozen variant
    - `20mmBrass` and `40mmBrass`
    - `UnderwaterEmptyBrass`
  - How they behave:
    - They spin and bounce, with the sounds `weapons/casing` and `weapons/shell` from `SNDINFO.BD`. Shells give off
      `CasingSmoke` while they fly.
    - Each then rests on the floor for good, on one of several resting frames.
  - Sprites: `C4S3` (brass) and `C4S2` (shells).
  - Schism's weapons spawn them from their own fire frames, through spawner actors such as
    `A_FireCustomMissile("PistolCaseSpawn", ...)`. The spawner then fires the casing to the side with
    `A_CustomMissile`.
  - Two Schism dependencies:
    - the ACS cleanup scripts `BDCheckJanitor` and `BDCheckJanitor2`
    - a `LowGraphicsMode` inventory check that removes resting casings
- **DRLA 1.1.5** has a casings setting, but it is commented out (`//server int DRLA_guncasings = 4;` in `cvarinfo.txt`).
  DRLA guns spawn no casings.
- There is no art for rocket or energy-cell housings in the mods we have. Schism's grenade brass is the closest.

## Proposed approach (not approved, not built)

- **Detecting a shot:**
  - A Doomerfall handler watches the held ballistic gun's loaded rounds and spawns one casing per round used.
  - This counts trigger pulls, so a shotgun blast gives one shell, not one per pellet.
  - Turning Schism's casings on alone is not enough, because DRLA's fire frames never spawn them.
- **Casing type by ammo:**
  - bullets give brass
  - high-power or rifle rounds give heavy brass
  - shells give shotgun shells
  - rockets and cells give nothing until there is housing art
- **Ejection:** out to the player's right and up, with random spread, like Schism's spawners.
- **Cleanup:** our own cap on resting casings that removes the oldest first, in place of Schism's cleanup script. That
  matters on slaughter maps. The cap would start at 200.
- **Ownership:**
  - Casings belong to Doom's live area.
  - They are not saved to Daggerfall, and they work without Daggerfall.
  - Ballistic guns only, matching the muzzle flash and smoke work.
- **Assets:**
  - We write our own casing actors, which use Schism's sprite and sound names.
  - The build copies the sprites and sounds from `GameMods/ExtractedData/Schism_097D`, as the burn-look test did with
    Schism's flame sprites. They are not committed.
- **Check:**
  - A UZDoom run with DRLA that fires a pistol, a shotgun and a rifle.
  - Screenshots of the casings on the floor.
  - The cap removes the oldest casings.

## Related

- Muzzle shimmer and smoke shaders: `work/notes/20261208-muzzle-offgassing-research.md` and `tools/offgas/`, on branch
  `material-tint-f14`.
- Flash layers: `tools/flash_layers/`, on the same branch.

## Open for the owner when refined

- The cap on resting casings: is 200 right, or should casings stay longer?
- Rocket and energy-cell housings: these need new art. Skip them, or make our own?
