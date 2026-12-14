# A projectile tagging class that works in base Doom

Priority: unknown
Feature: Ammo and ammo tiers; Gun materials
Order: 0
Summary: a class that marks each projectile with the gun, gun material and ammo that fired it. Works on the normal UZDoom and ships in our pk3.

Draft, not approved. Model: opus. Lane: `ammotypes` 00, before `ammotypes` 01.

Make a ZScript class that marks each projectile with the gun that fired it, the gun's material, and the ammo's type and material. The
mark stays until the projectile hits, and is passed on to whatever the projectile spawns, such as an explosion or fragments. It must
work on the normal UZDoom, because the ammo types and gun materials will become their own Doom mod later
(`work/backlog/ammo-and-materials-mod.md`).

We already have a tag that says which gun fired a projectile (`DoomerfallShots.zs`), but it can't be used on its own: it tags nothing unless
there is a Daggerfall character, stores Doomerfall's gun skills, and uses functions from our own engine changes (`DD_SpawnedBy`,
`DD_SpawnSerial`). Those functions say exactly which projectile spawned which fragment. That file's comments describe the older rules that
work without them. Doomerfall should end up with one tagging system, so the gun skills should build on the new class.

Owner's words (2026-12-13):
- "One thing I am concerned about is I do eventually want to extract this ammo and material type code to work bug free as a
  separate doom mod from the rest of doomerfall. So I would like us to make sure we're doing this tagging in a way that is something that
  when we go make that mod we can pick up. Also take a backlog for that."
- "Yeah I guess just keep these details in the future backlog doom mod task that we do need to extract the projectile tagging system
  somehow in the doom engine so yeah... we probably should make a class for this. Actually, to that end we need to split this off into a
  pre task that is making this class that's compatible with base doom and getting it into our Doomerfall pk3 in some capacity ideally."

Done when:
- On a UZDoom without our engine changes, with only this class and a small test mod loaded, a rocket keeps its gun, material and ammo after
  the player switches guns, and its explosion has the same ones.
- The class ships in the Doomerfall pk3 and Doomerfall uses it. The gun skills that read the old tag still work as before.
- The notes say where the normal UZDoom can't identify a projectile's source as exactly as our build does.
