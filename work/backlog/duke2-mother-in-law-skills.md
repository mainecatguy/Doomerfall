# Skills for the Duke 2 Rifle and the Mother-in-Law

Priority: extremely low
Feature: unknown
Section: Late development polish
Summary: card complete; extremely low priority.

**Status:** backlog, extremely low priority (owner, 2026-12-09). Card complete. **Model:** opus.

Two DRLA guns have no weapon skill today (`mods/doomerfall/src/zscript/DoomerfallWeaponCategory.zs`). Research:
`work/notes/20261128-060249.md`. Decision: `gamedesign/decisions/20261209-unclear-drla-gun-skills-owner.md`.

- **Mother-in-Law** (self-reloading rocket launcher): Explosives. It has no rocket ammo, so it needs its own entry.
- **Duke 2 Rifle** (Rigelatin Assault Weapon; normal, laser, rocket and flamethrower modes): skill by firing mode,
  unless that takes more than about 25 lines of code that do nothing when the Duke 2 Rifle is not present (owner,
  2026-12-09). Otherwise Energy Weapons. Say in the notes which you did and why.

The Shredder Pistol (Pistols), Lightweaver (Energy) and Nano Plasma Shotgun (Energy + Shotguns) already match the
owner's answer; check them and change nothing.

Done when:
- A test shows the Mother-in-Law uses Explosives and the Duke 2 Rifle uses the chosen skill (per mode, if done), and
  the other three guns are unchanged.

If some part of this card can't be done as written, make the fixes you can, and say in the notes what couldn't be done
and what remains.
