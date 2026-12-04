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
| Sprites | Every mod keeps its own art: the mods' sprite names whose art differs from DRLA's (Schism 46, Walpurgis 3), and Walpurgis's that differ from Schism's (79), are renamed (`ZS..`, `ZW..`). So Schism's graphics win over Walpurgis's and DRLA's over both, in any order. |
| Class names in both Schism and Walpurgis | Schism keeps them (its Frost and Fire spells use `IceDagger`, `FireSpear`...); Walpurgis's become `DFCW_<name>`. |
| Walpurgis `Inventory.RestrictedTo` | Removed, so `DoomerfallPlayer` can hold its weapons. |
| Menus, title | Main, class, episode, skill and options menus, the default menu style and Walpurgis's TITLEMAP are removed. |
| Encounter armies | Schism and Walpurgis monsters stay out (owner, 2026-12-03): each patched copy carries `doomerfall_noencounter.txt`, which `EncounterPool.zs` reads. |
| ACS | No clashes: Schism's numbered scripts and both mods' named scripts do not overlap each other or DRLA's (checked on the compiled libraries). |

## Known gaps

- Sounds that share a name (cosmetic) still go to the last-loaded mod.
- Schism's global ACS still runs its ENTER/OPEN scripts (backpack, reload settings, vehicle input, freeze-grenade
  givers); in the paired runs the player's class, inventory, weapons and DRLA checks were unchanged by them.
- The given weapons are only reachable: Schism spells and Walpurgis weapons still need their own mana, class items and
  Daggerfall-side items (skills, prices, drops). That is later work.
