# Schism and Walpurgis beside DRLA

Lets a bridged Doomerfall game load Schism (0.97D and its patch) and Walpurgis (JT 1.0-A) with DRLA, and play exactly as
with DRLA alone, while their weapons can still be given to `DoomerfallPlayer` (for the later Schism spells and the
Walpurgis Druid set). Standalone UZDoom never loads any of this and keeps whatever the mods do.

Two parts:

- `scripts/modcompat/patch_mods.py` makes patched copies of the player's own Schism and Walpurgis pk3s (outside the repo;
  `scripts/play/install.py` runs it when both are in GameMods). Its docstring lists every change.
- `modcompat.pk3` (built from `src/` by `scripts/modcompat/build_pk3.py`), loaded last. Its KEYCONF sets the player class
  list back to `DoomerfallPlayer`, in case an unpatched Schism (which clears the class list) is loaded. It also holds the
  `dd_modcompat_test` test hook.

## Load order

Mods first, Doomerfall last:

1. `walpurgis-dfc.pk3` (patched `+Walpurgis-JT-1.0-A.pk3`)
2. `schism-dfc.pk3` (patched `Schism_097D.pk3`)
3. `schism-patch-dfc.pk3` (patched `Schism_097D_Patch.0.1_Public.pk3`; always after Schism)
4. `DoomRL_Arsenal_1.1.5.pk3`, `DoomRL_Monsters_Beta_7.3.pk3`, `drlax_1.2b.pk3`
5. Doomerfall's data and pk3s (`doomerfall.pk3`, `doomerfall-drla.pk3`)
6. `modcompat.pk3`

The patched copies do not depend on the order: in tests the mods loaded after DRLA (DRLA, Schism, its patch,
Walpurgis) played the same.

## What wins where

| Clash | Outcome |
|---|---|
| Player class | `DoomerfallPlayer` only (Schism's class lines removed; modcompat.pk3 re-adds the class anyway). |
| Weapon slots and keys | DRLA's/Doomerfall's. The mods' `setslot` and `defaultbind` lines are removed; their key menu entries stay, unbound. |
| HUD | Doomerfall's on generated maps; DRLA's SBARINFO elsewhere. Schism's SBARINFO and Walpurgis's status bar class are removed. |
| Skills | DRLA Monsters' list; the mods' `clearskills` and skills are removed, so `removeskill adaptive` keeps working. |
| Stock Doom items and monsters | DRLA's replacements. The mods' `replaces` of outside classes and their editor numbers are removed. |
| Sprites | Every mod keeps its own art: the mods' sprite names whose art differs from what a DRLA game shows (the IWADs' sprites with DRLA's on top), and Walpurgis's that differ from Schism's, are renamed (`ZS..`, `ZW..`; Schism 103 prefixes, Walpurgis 88 with the current files). So Schism's graphics win over Walpurgis's and DRLA's over both, in any order. File paths (brightmap and model files) and quoted class names are never rewritten, and sprite-folder files that are not frames (icons such as `ARTIHRAD`) keep their names. |
| Other graphics, flats, textures, fonts, sound files | A mod's copy of a lump name that stock Doom or DRLA has is left out (theirs wins); so is Walpurgis's copy of one Schism has (Schism wins). TEXTURES definitions, brightmaps, lights (GLDEFS) and models (MODELDEF) on stock or DRLA names and actors are removed, as are decal generators on outside actors. |
| Sounds | SNDINFO lines for sound names stock Doom or DRLA define are removed, so their sounds play in any order. |
| TERRAIN, ANIMDEFS | Removed from both mods (they change stock flats: splashes, animated textures and switches). |
| Class names in both Schism and Walpurgis | Schism keeps them (its Frost and Fire spells use `IceDagger`, `FireSpear`...); Walpurgis's become `DFCW_<name>`. |
| Walpurgis `Inventory.RestrictedTo` | Removed, so `DoomerfallPlayer` can hold its weapons. |
| Menus, title | Main, class, episode, skill and options menus, the default menu style and Walpurgis's TITLEMAP are removed. |
| Encounter armies | Schism and Walpurgis monsters stay out (owner, 2026-12-03): each patched copy carries `doomerfall_noencounter.txt`, which `EncounterPool.zs` reads. It also lists the engine's Heretic, Hexen, Strife and Chex classes, whose sprites the mods supply. |
| ACS | No clashes: Schism's numbered scripts and both mods' named scripts do not overlap each other or DRLA's (checked on the compiled libraries). Every automatic script in Schism's libraries (OPEN, ENTER, RESPAWN, DEATH, ...: 41; backpack, reload settings, vehicle input, freeze-grenade givers) is made a closed script, so nothing runs unless a weapon or key calls it. Script numbers, names and code are unchanged. Schism ships `Acs/LFSHITEM` (the Lifeshield Sphere's two scripts) as uncompiled source, which UZDoom rejects with "acs/lfshitem: invalid ACS module" on every map and which left the sphere unusable; the patcher puts the same scripts in its place, compiled (`scripts/modcompat/lfshitem_acs.py`). |

## Known gaps

- Sound names Schism and Walpurgis both define (not stock or DRLA ones) go to the last-loaded mod (cosmetic).
- Schism weapons that relied on its automatic scripts (for example setup done on ENTER) may need them back; the later
  Schism spells card can call them from Doomerfall's side.
- The given weapons are only reachable: Schism spells and Walpurgis weapons still need their own mana, class items and
  Daggerfall-side items (skills, prices, drops). That is later work.
