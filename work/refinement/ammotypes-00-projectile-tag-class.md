# Make projectile tagging its own reusable system

Priority: unknown
Feature: Ammo and ammo tiers; Gun materials
Order: 0
Summary: a projectile tagging class with a small, clean engine extension, separate from the rest of Doomerfall so another mod can use it.

Draft, not approved. Model: opus. Lane: `ammotypes` 00, before `ammotypes` 01.

Every projectile should be marked, when it is fired, with the gun that fired it, the gun's material, and the ammo's type and material. Whatever
the projectile spawns, such as an explosion or fragments, gets the same mark. Nothing may be guessed from distance or timing. The ammo types and
gun materials will become their own Doom mod later (`work/backlog/ammo-and-materials-mod.md`), so this must lift out cleanly.

Most of it exists, tied to Doomerfall. This is mainly a decoupling job:
- **Engine:** `UZDoom/src/dd_shotsource.cpp` and its one-line hooks record which actor spawned which. It's small, but only works while
  Daggerfall is connected. Make it general, simple and clean enough for the owner to send to UZDoom as a PR.
- **Tagging class:** `DoomerfallShots.zs` mixes the tag with Daggerfall character checks, Doomerfall's gun skills, and older rules that guess the
  source from distance. Pull the tagging out into its own class.
- **Doomerfall's systems:** the gun skills, gun enchantments, kick and skill XP read the old tag. They should use the new class, which
  knows nothing about them.

Owner's words (2026-12-13):
- "One thing I am concerned about is I do eventually want to extract this ammo and material type code to work bug free as a
  separate doom mod from the rest of doomerfall. So I would like us to make sure we're doing this tagging in a way that is something that
  when we go make that mod we can pick up. Also take a backlog for that."
- "Yeah I guess just keep these details in the future backlog doom mod task that we do need to extract the projectile tagging system
  somehow in the doom engine so yeah... we probably should make a class for this. Actually, to that end we need to split this off into a
  pre task that is making this class that's compatible with base doom and getting it into our Doomerfall pk3 in some capacity ideally."
- "Well we do need to tag the projectiles not work it out. It's okay if we need to extend UZDoom engine - I can always send them a PR - as
  long as the engine extension is simple and clean. So, we need to have our projectile tagging system but ideally feed back into the
  other systems such that the tagging itself is something we can easily extract and reuse. That's where this code clean up may be,
  decoupling."

Done when:
- Our UZDoom with only the tagging class and a small test mod loaded, no Doomerfall and no Daggerfall, keeps a rocket's gun, material and
  ammo after the player switches guns. With two guns' projectiles close together, every explosion and fragment has its own projectile's mark.
- Doomerfall's pk3 includes the class, and everything that read the old tag works as before.
- The engine extension is one self-contained change with no Doomerfall names or checks in it, and the notes describe it as a UZDoom PR would.
