# Ammo types and gun materials as a separate Doom mod

Priority: unknown
Feature: Ammo and ammo tiers; Gun materials
Section: After initial release
Summary: take the ammo types and gun materials out of Doomerfall as a Doom mod that works without Daggerfall.

**Waiting on:** the `ammotypes`, `gunflash` and `projectiletag` cards being finished. How the mod draws gun colours and flashes is still open (below).

Owner (2026-12-13): "One thing I am concerned about is I do eventually want to extract this ammo and material type code to work bug free as a
separate doom mod from the rest of doomerfall. So I would like us to make sure we're doing this tagging in a way that is something that
when we go make that mod we can pick up. Also take a backlog for that."

Owner (2026-12-13), told that the tag and the drawing depend on our engine changes: "Yeah I guess just keep these details in the future backlog doom mod task that we do need to extract the projectile tagging system
somehow in the doom engine so yeah... we probably should make a class for this. Actually, to that end we need to split this off into a
pre task that is making this class that's compatible with base doom and getting it into our Doomerfall pk3 in some capacity ideally."

Owner (2026-12-13), on the normal UZDoom having to guess which projectile spawned a fragment: "Well we do need to tag the projectiles not work it out. It's okay if we need to extend UZDoom engine - I can always send them a PR - as
long as the engine extension is simple and clean. So, we need to have our projectile tagging system but ideally feed back into the
other systems such that the tagging itself is something we can easily extract and reuse. That's where this code clean up may be,
decoupling."

Known so far, from reading the code:
- Gun colours, and soon the ammo flashes, are drawn by C++ inside our UZDoom (`UZDoom/src/dd_tint*.cpp`). An ordinary Doom mod file can't
  contain that. On the normal UZDoom, the mod would need another way, such as shipping guns that are already coloured.
- **Projectile tagging:** `projectiletag` 01 makes it a separate class with a small engine extension, which the owner can send to UZDoom as a PR.
  Until UZDoom accepts it, the mod needs our build.
- The damage bonuses and the choice of loaded ammo live in Daggerfall (`DoomerfallAmmoTiers.cs`, `DoomerfallAmmo.cs`). The mod needs its own.
- `ammotypes` 01's notes will list what else ties the code to Doomerfall.
