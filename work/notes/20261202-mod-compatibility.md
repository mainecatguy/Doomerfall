# Making DRLA, Schism and Walpurgis weapons play together (research, 2026-12-02)

Owner request: "make DRLA, schism and walpurgis weapons all play nice together (you can install the wads together and they
don't fight or overwrite the hud)". Read-only research; nothing in the repo changed except this note.

## Summary and difficulty

**Overall: LARGE if "play nice" means the Schism and Walpurgis guns are usable and balanced in Doomerfall; MEDIUM if it only means
"install them together, nothing breaks, Doomerfall's HUD and DRLA stay in charge".**

- All three load together in every order I tried (UZDoom startup check, exit 1337 seen as 57 through the job wrapper, which
  keeps the low byte). No fatal errors. About 1,500 script warnings, mostly DRLA X and Schism's own.
- Nothing "fights" at the load level. The damage is silent: the **last-loaded mod's** HUD, spawners, skills and weapon slots win,
  and **Schism's KEYCONF throws away the player class list**, which kills Doomerfall's `DoomerfallPlayer`.
- The hard part is not conflicts. It is that Doomerfall is built around DRLA's guns: weapon categories, ammo tiers, the loot
  table, shop stock, the weapon-token table, reload and mod packs all name DRLA classes. Schism and Walpurgis guns would load and fire,
  but Daggerfall would know nothing about them (no skill, no price, no ammo link, no drops).
- Walpurgis weapons cannot be held by anyone but its four classes (`Inventory.RestrictedTo`). Schism weapons can, by accident of how
  its `ForbiddenTo` lists are written.
- Rough sizes: load-safety layer (small, ~1 card), class/slot/KEYCONF fixes (small), HUD policy (small), Schism weapons into
  Doomerfall's item system (large), Walpurgis weapons (very large, see questions).

## What I ran

UZDoom from `D:\dev\DoomDaggerfall-build\batch24\uzdoom\Release`, DOOM2.WAD, through `quiet_run.py`. First `-norun` load checks
(all PASS, no fatal): DRLA set; Schism + patch; Walpurgis; DRLA+Schism; Schism+DRLA; DRLA+Walp; Walp+DRLA; DRLA+Schism+Walp;
Walp+Schism+DRLA. Then a 10-tic probe (a small event handler in my scratchpad, not in the repo) on `MAP01`, logging the player class
list, status bar class, spawner replacements, start weapons and weapon slots, for those orders and for each with Doomerfall's
`doomerfall.pk3` + `doomerfall-drla.pk3` zipped from `mods/doomerfall`. Logs: `...\scratchpad\runs\p_*.log`.

Probe results (class list / status bar / player):

| Load order | Player classes | Status bar |
|---|---|---|
| DRLA x3 | 13 DRLA classes | SBARINFO (DRLA) |
| Schism | 4 Schism classes (Sorcerer etc.) | SBARINFO (Schism) |
| Walp | 4 Walpurgis classes | `SpecialHexenStatusBar` |
| DRLA + Schism | 4 Schism classes (DRLA's gone) | SBARINFO (Schism's file wins) |
| Schism + DRLA | 4 Schism classes (DRLA's gone) | SBARINFO (DRLA's file wins) |
| DRLA + Walp | 4 Walpurgis classes | Hexen bar |
| Walp + DRLA | 13 DRLA classes | SBARINFO (DRLA) |
| DRLA + Schism + Walp | **4 Schism classes** | Hexen bar |
| Walp + Schism + DRLA | **4 Schism classes** | SBARINFO |
| DRLA + Doomerfall (today) | `DoomerfallPlayer` | SBARINFO |
| DRLA + Schism (+ Walp) + Doomerfall, any order | **4 Schism classes, DoomerfallPlayer gone** | varies |

## Conflicts

Size: S = under a day of work, M = a card, L = several cards.

| # | What | Mods | Effect in game | Likely fix | Size |
|---|---|---|---|---|---|
| 1 | Schism `KEYCONF` runs `clearplayerclasses` then `addplayerclass` x4. KEYCONF is parsed after MAPINFO and with `setslotstrict` on (default) clears every class. | Schism vs Doomerfall, DRLA, Walp | Doomerfall's single `DoomerfallPlayer` is replaced by Schism's Ranger/Paladin/Sorcerer/Corvus. New Game gives a Schism class (Sorcerer in my probe), not Doomerfall's player, in every order. Breaks the "no class" rule. | Our pk3 (loaded last) adds its own `KEYCONF` with `clearplayerclasses` and `addplayerclass DoomerfallPlayer` (all KEYCONF lumps run in load order). Without Schism it does nothing. | S |
| 2 | Schism `KEYCONF` `setslot 0-9` lists (strict: clears slots) | Schism vs DRLA, Walp | Slots become Schism's list; DRLA and Walp guns not listed get no number key. In the Schism probe slot 1 held only Schism weapons. Doomerfall uses its own hotkeys, so only matters standalone. | Later `KEYCONF` in our pk3 re-issues DRLA's slots, or accept Doomerfall's hotkeys and ignore. | S |
| 3 | Status bar: DRLA (SBARINFO lump), Schism (SBARINFO lump, 2,400 lines), Walpurgis (`StatusBarClass` in MAPINFO plus its ZScript bars). Engine rule: whichever definition is in the latest file wins whole (`shared_sbar.cpp`). | all three | Exactly one HUD, chosen by load order. The others' ammo and mana readouts vanish. Walpurgis says its HUD is incompatible with others. | On Daggerfall maps Doomerfall already replaces all of them (see below). Elsewhere, pick DRLA's by loading it last, or set `StatusBarClass` ourselves. | S |
| 4 | Spawners: all three replace stock Clip, Shell, Shotgun, Pistol, Chainsaw, Stimpack, Soulsphere, Backpack, armours, plasma, BFG, rocket launcher and the monsters (~120 stock classes replaced by two or three mods each). | all | Last loaded wins per stock class; unreplaced ones keep an earlier mod's (probe: with Walp last, Clip becomes `SpawnerAmmo1`; with DRLA last, Pistol stays `SpawnerP` from Walp). Stock-WAD maps get a random mix of three mods' items; Walpurgis ammo is Hexen mana, useless to Doom guns. | Doomerfall already spawns concrete classes with `NO_REPLACE` on its own maps. For WAD maps: a compat step that kills the Schism and Walpurgis spawners (see approach). | M |
| 5 | Duplicate class names: `FireSpear`, `IceDagger`, `IceDagger1`, `IceSpear`, `Necromancer`, `PistolZombie`, `Zedek` (Schism and Walp); `VolcanoTBlast`, `BeastBall2`, `Berserker_Melee_Attacks` and two player-sprite pseudo-classes inside Schism and its patch; `Hit` (DRLA X vs Schism). | Schism, Walp | Engine keeps the first-loaded definition and renames the later one. Walp first: Walp's Crusader FireSpear and Magister Algor ice weapons keep their classes, Schism's are renamed (Schism's own Fire and Ice weapons then use Walp's projectiles). Schism first: reverse. | Pick the order by which pair of weapons matters; or rename in a build-time patch (needs a regex over the local pk3). | M |
| 6 | Sprite lump clashes. Schism vs Walp share 1,888 sprite lump names, 1,660 with different art (SKEL, SOR2, MAGE, SRCR, IMPX, CYBR and others). DRLA vs Schism 492 shared, 465 different (CIMP, BARO, ARAC, **DEAG**, **MPIS**, SHOK, RAIL, FLME...). DRLA vs Walp 123 (VILE etc.). | all | Last pk3 wins the frame, for every actor that uses it. Owner expects Schism to win some shared weapon graphics: that happens only if Schism loads after Walpurgis (and after DRLA for the DRLA clashes). Losing mod's weapons or monsters draw wrong frames and offsets. | Same order rule as #5, or prefix-renaming like `scripts/ch-compat/build_pk3.py` already does for Colourful Hell. Most shared names are monsters and Hexen art, not guns; weapon-relevant ones are a short list I can produce. | M |
| 7 | Sound lumps: DRLA/Schism 17 shared (`DSPISTOL`, `DSBFG`, barrel explosions...), DRLA/Walp 16, Schism/Walp 82. | all | Later one wins; a pistol sounds like another mod's. Cosmetic. | Ignore, or SNDINFO aliases. | S |
| 8 | Skills: DRLA Monsters runs `clearskills` and defines 8; Walpurgis `Clearskills` defines 5; Schism adds 4. Probe skill counts: DRLA 8 (3 in my readout), Schism 4, Walp 2. | all | Skill list is whoever loaded last. Doomerfall's `removeskill adaptive` assumes DRLA's list is intact (it is DRLA's last skill); if Walp loads after DRLA, the list is Walpurgis's and the line does nothing. DRLA's monster skill behaviour changes. | Load Walp and Schism before DRLA, or re-issue DRLA's skills in our MAPINFO. | S |
| 9 | Walpurgis `RestrictedTo` (30-odd items, one class each: Myrmidon, Crusader, Magister, Druid). Schism uses `ForbiddenTo` lists (Sorcerer-only spells are `ForbiddenTo` the other three). | Walp, Schism | `DoomerfallPlayer` is none of the four Walp classes, so it **cannot pick up or hold any Walpurgis weapon**; `GiveInventory` fails. Schism weapons are allowed to it, but its class-gated ones (Sorcerer spells, Paladin gear) would all be available to Doomerfall's player with no class gate. | Walp needs a build-time rewrite of the DECORATE text (drop `RestrictedTo`), done on the local pk3 at install. Schism needs a decision on gating (owner). | M for Walp, S for Schism |
| 10 | Walpurgis weapons are bound to its player class: start items (`GladiusInHand`, combo counters, `DoneStartupProcessWalp`), Mana1W/Mana2W ammo, Reload as tertiary fire, three event handlers (`StepEventHandler`, `GibbetFixingEventHandler`, `HPModifierHandler`), `walp_*` cvars, RPG mode. Schism's are bound to `Schism_BasePlayerClass` (`puke 301/303/315` kick, reload, grenade; ACS `Schism_Scripts`, ~40 numbered scripts such as 230, 261-277, 1213, 2030-2037; mana pools, `Schism_DoomBackpack`). | Walp, Schism | The weapons load and appear, but combos, stances, kick-while-reloading, mana recharge and spell selection depend on class items and ACS that `DoomerfallPlayer` does not have. Expect partial or broken weapons. | Give `DoomerfallPlayer` the needed start/token items per weapon; test each weapon (big list). | L |
| 11 | Ammo systems. DRLA: RLClip, RLShell etc. (magazine = Ammo1, reserve = Ammo2). Schism: ~30 ammo types (Clip2, AmmoShell, Clip1/2/3, PlasmaAmmo, `Zeal`, `Rage`, meat, mana, power charges, 15+ more). Walp: Mana1W, Mana2W only. | all | Three unconnected ammo economies. Doomerfall's HUD, ammo tiers (`DoomerfallAmmoTiers`), shop stock, prices, `UseFromDaggerfall` and `DD_AmmoValue` expect DRLA ammo and Doom's four stock ammo families. Schism rage/zeal and Walp mana have no Daggerfall counterpart. | Needs an owner decision (below). Technically: a mapping table plus per-type price. | L |
| 12 | Weapon categories and skills: `DoomerfallWeaponCategory` derives Pistol/Shotgun/Automatic/etc. from ammo and DRLA tokens (`RLPistolTypeWeapon`...) and from `DoomerfallWeaponTokens` (a generated table of DRLA class names). Unknown guns read as `Other`. | Schism, Walp | A Schism rifle gets no Daggerfall skill, no skill XP, no perks, no damage rules. Walpurgis swords are melee flagged (`MELEEWEAPON`) so they may work as Melee, but magic staves map to nothing. | Extend the category rules and the token tool for the new classes; owner decides what each Schism/Walp weapon "is". | L |
| 13 | Daggerfall item side: `dd_items.cpp` and `DoomerfallLootTable` name DRLA classes only (pickup `RLBaseWeaponPickup`, `RL<Weapon>Pickup[Modded]`, `RLFist`, `RLPistol`). | Schism, Walp | They cannot be bought, dropped, stored in Daggerfall's inventory or hotkeyed. Also the new-game starter gun is hard-coded to `RLPistol`. | Pickup/item definitions per new weapon, loot-table entries, Daggerfall side items. Same size as the DRLA work already done, per weapon. | L |
| 14 | Encounter pool scans **every** actor class (`AllActorClasses`) and keeps monsters it can name-match (`*Imp`, `*Zombie*`, `*Demon*`...). | Schism, Walp | Schism's and Walpurgis's monsters would join Doomerfall's encounter pool (the owner wants DRLA monsters). Their spawner classes are skipped ("replaced-by"), but the actual monster classes (`TougherImpW`, `BrutalFireDemon`...) pass. | Add an allow-list by source or `exclude` patterns (`exclude` rules exist in `doomerfall_encounters.txt`); cheapest is skipping classes whose names are not in DRLA's set. | S |
| 15 | Default key binds. Schism: Q kick, G grenade, R reload, H taunt, V, N, J, K, F, I, Z, C. Walp: H, G, K, F, N. DRLA: L, V, B, C, M. Doomerfall: Q Info, I inventory, K fast travel, J journal, Z rest, P, T, Y, U, N Find NPC. | all | Same default key doing two things. `defaultbind` only fills an unbound key, but Find NPC's engine default only takes N "when N is free", so Schism's N bind steals it. | Doomerfall's binds written at launch (`+bind`) win over defaults; adjust launcher for new keys; document. | S |
| 16 | CVARINFO: Schism (`bd_*`, `schism_*`), Walp (`walp_*`), DRLA (`rl_*`). Names do not clash. | all | None. Walp's `walp_monsterreplace` (spawners honour it) is a useful off switch. | Use `+walp_monsterreplace 0`. | S |
| 17 | ACS: no library lump name clashes (checked all `acs/` folders). DRLA's scripts are named; Schism uses numbered scripts (230, 261-277, 1213-1216, 2030-2037, 2089, 2093) plus `puke` numbers 301-315. I did not check Walpurgis's numbers or collisions between Schism's and Walp's numbered scripts. | Schism, Walp | Unverified; a collision would run the wrong script. | Compile-time check of script numbers; low risk. | S |
| 18 | `LANGUAGE`, `MENUDEF`, `GLDEFS`: each mod ships them; all lumps merge, same-string keys take the later. Schism's `gldefs` has 4 parse errors, DRLA Monsters' menudef 2 (on their own, not conflicts). Walpurgis `clearepisodes` (its Doom 2 filter) and Schism's `episode EDAY01` change the episode menu; `TITLEMAP`, intermission and credits pages come from the last. | all | Menus and title screen look like whichever loaded last. Bridged games skip them. | Ignore. | S |
| 19 | Load-time noise: 1,500+ warnings; `Midas_Statue_Fatality` unknown class errors appear in every run including DRLA-only (not a new problem). | all | None. | Ignore. | - |

## What Doomerfall already sidesteps

- **HUD on Daggerfall maps.** `DoomerfallHud` (a `StaticEventHandler` using `RenderOverlay`) replaces Doom's and DRLA's bar whenever
  a bridge session is on a generated map (`DD_HudState`, `dd_faces.cpp`), gives the view the whole screen and routes Doom's
  messages into its own area. The three mods' status bars therefore do not matter there. Walpurgis's incompatible-HUD warning
  concerns only standalone Doom play. The HUD reads the held weapon generically (`ReadyWeapon`, `Ammo1`, `Ammo2`, `GetTag()`), so any gun
  at least shows a name and ammo; mod-specific meters (mana, rage, stance) would not show.
- **Player class.** `doomerfall-drla.pk3` defines `DoomerfallPlayer` and sets `PlayerClasses` to it, so DRLA's class menu never
  shows. This is the thing Schism's KEYCONF breaks (#1).
- **Pickups.** Doomerfall markers spawn concrete DRLA classes with `NO_REPLACE`, so the spawner war (#4) does not touch generated maps.
- **Weapon handout.** Guns go through Daggerfall's inventory and Doomerfall's hotkeys, not slot numbers, so Schism's `setslot`
  mostly does not matter in bridged games.
- **Skills.** `removeskill adaptive` already tolerates a missing skill.

## Recommended approach

1. **Decide the scope first** (questions 1-3). It decides between "installable together" and "all guns playable with Daggerfall rules".
2. **A Doomerfall compatibility pk3, loaded last** (precedent: `mods/ch-compat`, `mods/doomerfall/drla-src`), with
   text we own only:
   - `KEYCONF`: re-add `clearplayerclasses` / `addplayerclass DoomerfallPlayer` and DRLA's slots (fixes #1, #2).
   - `MAPINFO`: PlayerClasses, skills, StatusBarClass policy for non-Daggerfall maps.
   - Event-handler/ZScript that removes or neutralises Schism and Walpurgis spawners and event handlers at world load (or
     `walp_monsterreplace 0`), and keeps their monsters out of the encounter pool (#14).
3. **A build-time patcher** (precedent: `scripts/ch-compat/build_pk3.py`; output goes outside the repo, never committed): rewrites the
   user's local copies to prefix-rename clashing sprites and classes (#5, #6), drop Walpurgis `RestrictedTo` (#9), and
   remove their monster spawners. This is the only way to change lumps in someone else's pk3.
4. **Load order** (mods first, Doomerfall last): Walpurgis, Schism, DRLA, DRLA Monsters, DRLA X, `doomerfall.pk3`,
   `doomerfall-drla.pk3`, compat. That gives Schism art over Walpurgis, DRLA over both, Doomerfall's HUD, class and skills on top.
   Class-name clashes (#5) then go to Walpurgis; the patcher can rename if that matters.
5. **Then per weapon**, in cards: add each Schism/Walp gun to the item mapping, category and token tables, ammo mapping, loot and
   shop tables (#11-13). Do a first batch (for example only Schism's pistols, rifles and shotguns that need no class items). Test each weapon
   by firing it in a quiet run.

## Questions for the owner

1. Scope: is "play nice" only "installable together without breaking Doomerfall" (medium, a few cards), or do you want Schism and
   Walpurgis guns as real Doomerfall items (shops, drops, skills, ammo, Daggerfall rules; large, about one card per few weapons)?
2. Which Schism and Walpurgis weapons should be included? Schism has about 90 weapon classes; Walpurgis about 30, all melee or
   Hexen-style magic, each with a class's tokens and mana. Even the owner's guess "some share graphics" suggests a short list: which are they?
3. Walpurgis mana and Schism spells (rage, zeal, mana, power charges): reuse Daggerfall magicka, DRLA cells, or leave them as their own
   pools? (Magic and weapon design are owner calls.)
4. Schism class gating: Sorcerer-only spells and Paladin gear: available to everyone, gated by Daggerfall class, or left out?
5. Load order preference when art clashes: Schism over Walpurgis over DRLA is my proposal from your note; is Walpurgis over DRLA acceptable
   where DRLA and Walp share names (VILE Archvile frames)?
6. Standalone (non-bridged) play: does the combined set need a working HUD and class choice outside Doomerfall, or only in bridged games?

## Suspected oversights

- Doomerfall's `drla-src/MAPINFO` `PlayerClasses` only protects against DRLA's class list, not against any KEYCONF `clearplayerclasses`
  from a user-installed mod (Schism triggers it). Confidence high (probe).
- The encounter pool accepts any hostile monster with a matching name from any loaded mod (`EncounterPool.Consider`); a user with Schism or
  Walpurgis installed gets their monsters in the army. Confidence medium (read code, not run).
