# Ammo types and gun materials as a separate Doom mod

Priority: unknown
Feature: Ammo and ammo tiers; Gun materials
Section: After initial release
Summary: take the ammo types and gun materials out of Doomerfall as a Doom mod that works without Daggerfall.

**Waiting on:** the `ammotypes` and `gunflash` cards being finished, and the owner saying whether the mod must run on the normal UZDoom or may
need our own build of it.

Owner (2026-12-13): "One thing I am concerned about is I do eventually want to extract this ammo and material type code to work bug free as a
separate doom mod from the rest of doomerfall. So I would like us to make sure we're doing this tagging in a way that is something that
when we go make that mod we can pick up. Also take a backlog for that."

Known so far, from reading the code:
- Gun colours, and soon the ammo flashes, are drawn by C++ inside our UZDoom (`UZDoom/src/dd_tint*.cpp`). An ordinary Doom mod file can't
  contain that. On the normal UZDoom, the mod would have to do it some other way.
- The tag that says which gun fired a projectile also uses our engine changes (`DD_SpawnedBy`, `DD_SpawnSerial`).
- The damage bonuses and the choice of loaded ammo live in Daggerfall (`DoomerfallAmmoTiers.cs`, `DoomerfallAmmo.cs`). The mod needs its own.
- `ammotypes` 01's notes will list what else ties the code to Doomerfall.
