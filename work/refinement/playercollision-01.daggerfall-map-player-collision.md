# Player collision that fits Daggerfall maps, on Daggerfall maps only

Priority: unknown
Feature: unknown

> **Sent back** by the manager, 2026-12-04. Branch `agent/playercollision-20261204-200853` (commit a94241bb + notes), notes `work/notes/20261204-200853.md`, demo `D:\dev\DoomDaggerfall-loop\review\player-collision-20261205b\play.bat`.
> 
> Done (three runs): on Daggerfall maps only, the narrowed width affects collision only, an old 10.5 radius resets on load, and walls at the corner of the player's box outside Daggerfall's round body no longer stop the player (`DD_LineOpening`, p_map.cpp). Standard WADs unchanged (E1M1 stock and DRLA identical). Seven-dungeon parity: invisible walls 1,559 to 1,261; ramp spots failing 777 to 572; body-shape 396 to 84. Missing geometry rose 1,037 to 1,157 and slope overlap 6,444 to 7,879, because the body can now stand where only a corner line stopped it.
> 
> Left, needing owner input or another card:
> 
> 1. **Body height against map geometry: 54 or 56?** The owner said "collision as a daggerfall character"; Daggerfall's character is 54 at world scale, but `architecture.md` line 48 says 56. 54 against geometry (56 kept for hits and view) fixes 74 of the 572; the parity scorer would also need 54.
> 2. **302 converter map differences.** Doom's converted map is solid where Daggerfall has air (example: a 3D slab with a 45 degree top tagged into a sector about 350 units away). The card forbids converter changes. A converter fidelity card (making it more faithful, never bending meshes) would be needed.
> 3. **96 parity reference leniency.** `tools/dungeon_converter/ExactParity.cs` `DfBlocked` starts the capsule's lower sphere 24 above the floor, so it ignores ledges between 24 and about 34 that stop Daggerfall Unity's real body. Who tightens it (converter or parity owner)?
> 4. **100 untraced.**
> 
> Play-test: whether sliding past corner pillars looks like clipping (list in the notes).

Approved by the owner, 2026-12-04. Decision: `gamedesign/decisions/20261204-adapt-player-not-meshes-owner.md`.

## Owner's words

"Do not compromise the fidelity of the converter, instead change player collision if we have no choice. ... We need to
take a card to:
Review the changed player width
Have the already changed player width apply to collision only.
Make a change to Doom when a daggerfall map is loaded apply this median collision rule.
Our modified collision rules should only apply when daggerfall maps are loaded.

We cannot ever compromise the meshes themselves, we adapt the character shape to fit them, that's a road to hell"

## Background

The exact-shape converter (`dungeonshape` 03 and 04; `tools/dungeon_converter/ExactShape.cs`, parity test
`exact_parity.py`) builds Daggerfall's geometry faithfully. Spots where Doom still stops the player are differences in
the player's body, not the map:

- **Ramps under low ceilings (777 parity samples in the seven test dungeons).** Doom takes the floor height from the
  highest point under the player's square box. Daggerfall's round body stands at the height under its centre, so it
  finds more headroom. This is the "median collision rule" the owner means: on Daggerfall maps, floor height comes from
  under the body's centre, as in Daggerfall.
- **Ledge rims and other body-shape groups** that `exact_parity.py` now reports separately (see the notes of
  `agent/dungeonshape-20261203-203416`, `work/notes/20261203-203416.md`). Say which of these the new rules also fix.
- The player's width was narrowed earlier (the 10.5 player; see `gamedesign/decisions.md`, grep width, radius and
  hitbox). Find what that change touches today and make it apply to collision only.

## Done when

- The narrowed width is reviewed: what it changes now, and confirmation that after this card it changes collision only.
- On Daggerfall maps, the player's floor height under the body follows Daggerfall's rule, and the ramp spots pass. Give
  the parity counts before and after for the seven dungeons, with the command.
- On a standard WAD, Doom's rules are unchanged (E1M1 stock and DRLA checks, and a movement check that shows identical
  behaviour).
- No converter or map geometry change.
- The paired checks from `test-procedures.md` for engine changes pass.
- Anything only a person can judge (how ramps and ledges feel) goes on the play-test list.

## Rules

- Keep the engine change small and easy to find, and gate it on a Daggerfall map being loaded.
- Monsters are out of scope unless the change touches them by accident; report it if it does.
- If a broken existing system blocks you, report `BLOCKED` with what is broken, the evidence and what you need.
- Notes in `work/notes/<run>.md`. Install a demo to a new folder under `D:\dev\DoomDaggerfall-loop\review\`.

Base: `agent/dungeonshape-20261203-203416` (has the parity groups). `dungeonshape` 04 is still running on the converter in another lane; do not change converter files.

## Continue context (manager, 2026-12-04)

Run 20261204-001520 (commits 6d9de449, 507df966, notes `work/notes/20261204-001520.md`) waits on two owner answers (floor rule; width against other actors). Not yet run: trapdoors, water, entries, 33-map smoke. Before any "standard WAD unchanged" claim for full installs, check that older installs and saves carrying radius 10.5 from the old overworld.pk3 are reset.

## Owner answers (2026-12-04)

1. "We want the player character to have collision as a daggerfall character." The player's body against map geometry is Daggerfall's character body (round, floor height from under its centre), on Daggerfall maps.
2. "Collision only applies to the things this would break i.e. game geometry." The Daggerfall body applies to map geometry only. Against monsters, projectiles and other actors the player keeps Doom's normal size (radius 16).

Note (manager): paired Daggerfall + Doom tests currently fail on this machine while the TV is off (Daggerfall Unity falls back to the AMD iGPU; `work/oversights/20261204-paired-tests-need-nvidia-display.md`). If that happens, record it and carry on with the standalone checks; do not debug it.

## Continue context (manager, 2026-12-04, second run)

Run 20261204-192912 (`agent/playercollision-20261204-192912`, last commit 635235de, notes `work/notes/20261204-192912.md`) ran out of budget. Done: the narrowed width affects collision only, an old 10.5 radius is reset on load, E1M1 movement identical (stock and DRLA), water, trapdoor, smoke and dungeon-entry checks pass. 175 of 777 ramp samples pass.

Its two questions follow from the owner's answer ("collision as a daggerfall character"):
- Body height against geometry: use Daggerfall's 54 against map geometry on Daggerfall maps (56 stays for hits and the view).
- Floor rule: keep the round-body rule, since the centre rule leaves 800 samples standing more than a step below where Daggerfall's capsule rests.

Next, in this order:
1. Check the parity reference first: `ExactParity.cs` (lines 10, 40-44) starts the Daggerfall capsule 24 units above the floor, so under low ceilings it may count spots as free where the real capsule would rise into the ceiling. Fix the reference if it is wrong and recount before changing the engine.
2. For the samples that still fail, log `P_LineOpening_XFloors` (`UZDoom/src/playsim/p_3dfloors.cpp` ~664) choices on a few of them, fix on Daggerfall maps only, rerun parity and the standard-WAD checks.
