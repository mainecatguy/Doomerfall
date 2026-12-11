# Gun loot pools: is a supported gun automatically in every source? (research, 2026-12-06)

Read-only research from the integration branch. Integration already contains the Rifles 02 commit (d7d9b142), so the
rifle findings below are true on integration, not only on overnight/rifles. No builds or runs. Line numbers are for
the integration working tree.

Short answer: no. There is a near-single list (WeaponValues.txt), and shops and quest rewards read it, so those two are
close to automatic. Dungeon loot markers do not read it for what can appear. Monster gun drops and the starting gun are
not driven by it. The "one set per class" rule keeps a gun out of games with the other base game.

## 1. Where the supported-gun list lives

The nearest thing to a single source of truth is
`daggerfall-unity-master/Assets/Resources/Doomerfall/WeaponValues.txt`. Each line is
`weapon <class> <set> <kind> <role> <tier> <weightKg> <share> <pickup classes>`. It is read by
`DoomerfallWeaponValues.cs` (Entry has one `set` string, line 25; `InSet(set)` filters on it, line 49).

How it is made:
- `tools/weapon_values/scan_weapons.py` ("the five supported weapon sets": Doom, Heretic, Hexen, DRLA (+DRLAX), Schism)
  scans `GameMods/ExtractedData` and the IWADs and lists every pickup-able weapon. So set membership for the five sets is
  discovered by scan, not typed.
- `tools/weapon_values/build_weapon_values.py` turns the scan into WeaponValues.txt. Tier comes from DRLA's tier folder
  (DRLA_TIERS map, line ~62), a hand table `STOCK` (class to kind, role, tier) for Doom/Heretic/Hexen, and a hand table
  `SCHISM` for Schism. Roles, kinds and tier multipliers are hand tables in the same script.
- Doomerfall's own guns are not in any scan. The four Realm667 rifles (lines 100-103, set DRLA) and the Heavy Rifle (line
  360, set Schism) were added by hand to the generated file. The script has no entry for them, so a rebuild drops them
  (the Rifles 02 notes say so, and the file's own comment says "Added by hand").

Other per-class hand lists exist, each a separate list a new gun must be added to for its own purpose: the rifle tag
(`DoomerfallRifleTag.zs`, derived from DRLA data by `tools/rifle_tag/derive_rifles.py`, with the Doomerfall rifles
added), `DoomerfallWeaponCategory.zs`, `DoomerfallWeaponTypes.zs`, `DoomerfallWeaponTokens.zs` (DRLA tokens per class),
and `tools/qa/gunsweep.py`. These are about behavior and skill, not loot, but they are the same "list of guns" in
spirit.

Also: which gun lines are "supported" versus merely loaded is not recorded anywhere except the scan's five sets. A mod
not in the scan (Walpurgis weapons, Schism weapons not in the SCHISM table or its skip list) is out of WeaponValues, so
out of every pool built from it. That matches the owner's rule that unsupported mod guns are not automatically in.

## 2. How each source picks guns

Shops: generated from the list. `DoomerfallShopLots.cs` `Guns()` (line 454) = `InSet(GunSet)`. `GunSet` is the set of
the starter pistol Doom reports (line 46-52). A gun roll (line ~500-535) picks a tier by weight (`gun_tier_weights`
60,30,20,10,6, only tiers the shop quality allows and that have guns), optionally thins a tier (`gun_tier_keep`), then
picks evenly within the tier. A new line in WeaponValues with the right set and tier is picked up with no code change.

Quest rewards: generated from the same list. `DoomerfallQuestRewards.cs` `GunFor` (line 61) uses
`DoomerfallShopLots.Guns()` too. The tier comes from the Daggerfall weapon's material (two materials per tier), then the
gun is picked within the tier, preferring a gun whose role matches the weapon kind (line 91-93), seeded by quest name.
Only weapons a quest makes are converted. Artifacts and arrows stay Daggerfall items.

Dungeon loot markers: hand-maintained snapshot, not the list. `tools/maploot/build_loot_table.py` reads
`work/notes/20261128-maploot-items.md` (every DRLA/DRLAX item seen in a survey of DRLA E2 maps, with counts), builds
class names as `RL{name}Pickup`, and writes `tools/dungeon_converter/LootTable.g.cs` and
`mods/doomerfall/src/zscript/DoomerfallLootTable.zs`. WeaponValues is read only to look up each gun's kind and tier (for
leans and the shop comparison), and a gun with no WeaponValues entry is left out. The table has 8 "Heavy..." DRLA guns
and no Doomerfall rifle. The stock fallback (used when DRLA is not loaded) is one generic gun per family (Pistol, Shotgun,
Chaingun, RocketLauncher, PlasmaRifle, Chainsaw; `STOCK_GUN`, build_loot_table.py line 45), so stock-Doom dungeons never
hold the SuperShotgun, BFG, or any Heretic/Hexen gun, and not the new rifles. Placement itself is
`tools/dungeon_converter/LootExport.cs`, with per-kind rates by DRLA tier name (`LootTargets`, line ~40).

Monster drops: not our list at all, as far as I found. Doom monsters drop whatever the loaded mods' DECORATE gives them
(stock Doom or DRLA's own drop spawners). The only monster-drop code we own is the Luck ammo drop
(`DoomerfallAmmo.zs`, ammo only). Daggerfall-rolled enemy loot (`DoomerfallDrops.cs RollEnemy`, line 192) rolls
Daggerfall items and I found no gun conversion on it. So a new gun appears in monster drops only if the mod that
defines it puts it in a monster drop table, which our Doomerfall rifles do not do. Uncertainty: I did not trace what
happens to a Daggerfall weapon that an enemy or a container holds (whether any code turns it into a gun); I found no
hook other than the quest one (`Item.cs:230`) and the shop path.

Treasure piles and containers: no gun path found. `DoomerfallGizmos.cs` hands out DRLA X gizmos from Daggerfall piles
(a sixth of the gizmo target). Guns are not rolled there. Same uncertainty as above.

Class starting gear: hand-coded. `DoomerfallStartingGun.cs` has a fixed row per skill (Pistols, Shotguns, Rifles,
Automatics, Explosives, Melee), line ~51 names `DoomerfallBoltActionRifle` for Rifles. That is intended (owner's
starting-gun table), not a loot pool.

## 3. Is rarity honored the same way?

No. Three different rarity models:
- Shops use WeaponValues tier names with their own weights (60/30/20/10/6) and shop-quality gating, then even within a
  tier. Within DRLA the tier is DRLA's own folder mapped to our tier names.
- Quest rewards use the Daggerfall material to choose the tier (so rarity follows the reward's material, with an even pick
  within the tier).
- Dungeon markers use DRLA's tier folders as kinds (GunCommon, GunExotic and so on) with per-room rates from a survey
  of DRLA E2, and weights within a kind equal to survey counts (when 50+ sightings) else even. WeaponValues tier is not
  what sets the odds here.
- Monster drops follow each mod's own tables.

Doomerfall's own guns get a tier in WeaponValues only (common/uncommon/rare), so they would be rare-weighted correctly
in shops and quests but have no rate in dungeon kinds unless someone adds them to the survey list.

## 4. How "sets" work, and the one-set problem

A set is the first column group of a WeaponValues line: Doom, Heretic, Hexen, DRLA, DRLAX (no lines of its own today:
all 226 DRLA lines cover it), Schism. The game picks one set per session: the set of the starter pistol class Doom
reports (`DoomerfallShopLots.cs` line 46-52: DRLA's RLPistolPickup gives DRLA, stock Pistol gives Doom). `Guns()` then
returns only that set's lines, so shops and quest rewards draw from one set.

Why a class can be in one set only: `Entry.set` is a single string and `InSet` is an equality test. A class has one line,
so one set.

For a gun that should be in both stock-Doom and DRLA games (all four Realm667 rifles; "always in the game, with or
without DRLA"): it is currently listed as set DRLA, so Doom-set games never see it. To be in both today it would need
two lines (same class, sets DRLA and Doom). I did not check whether the loader or other readers (`Find` by pickup class,
the starter detection, `InSet` over a duplicate class, or save/price lookups keyed by class) tolerate a duplicate class
name. That needs checking before just adding lines. A cleaner option is "set" becoming a list or a flag such as
"any" (see section 6).

The Heavy Rifle is set Schism on purpose ("DRLA shops never stock a gun that may not exist"), since modcompat.pk3 loads
only with patched Schism. Note: with DRLA and Schism loaded together the starter pistol is DRLA's, so the set is DRLA and
Schism lines are never drawn. I did not run it to confirm. If so, the Heavy Rifle and all Schism-only guns can never show
up in shops or quest rewards in the intended all-mods game either. Treat as a likely second problem, unconfirmed.

## 5. What is missing from what, today

Per source:
- Shops, quest rewards: the four Doomerfall rifles are missing in stock-Doom games (set DRLA). Everything else in the
  loaded set is in. The Heavy Rifle is missing whenever DRLA is the set (see above).
- Dungeon markers: missing are all four Doomerfall rifles in every game; the Heavy Rifle; every stock-Doom gun other than
  the six family stand-ins (no SuperShotgun, BFG, Heretic, Hexen, or Schism guns); and any DRLA gun the E2 survey never
  saw (the table is a sightings snapshot, not the full DRLA list). I did not count unseen DRLA guns: 226 DRLA lines in
  WeaponValues against the generated table's smaller item list.
- Monster drops: all Doomerfall guns (nothing drops them), and anything the base mods do not drop.
- Treasure piles and containers: no guns at all, as far as I found.

Per gun: the Bolt-Action, Infantry, Lever-Action (common) and Hunting (uncommon) rifles are in shops and quests in DRLA
games only, and nowhere else. The Heavy Rifle is in Schism-set shops and quests only.

## 6. What it would take to make it automatic (options, not a design)

Where the single list should live: WeaponValues.txt already is the reader-side list that shops and quests use, so
the lowest-friction choice is to keep it as the one list and make it complete.

Option A: keep WeaponValues.txt as the list, regenerate it fully.
- Move the hand-added Doomerfall guns into a small committed input (for example a section of `build_weapon_values.py`, or
  a `doomerfall_weapons.txt` the script merges), so a rebuild keeps them. Add a "sets" field that can name more than one
  set (or `any`), and change `Entry.set` / `InSet` accordingly.
- Make `build_loot_table.py` take its gun list from WeaponValues (every gun in a loot-eligible set, with tier from the
  line) instead of from the survey note, using the survey only for rate and weights where available, and an even share
  otherwise. Add a Doom/Heretic/Hexen/Schism fallback so stock games have more than six stock guns.
- Trade-offs: smallest change; survey-derived weights for existing DRLA guns can stay. Risk: it changes what dungeons
  roll (stock games get new guns), which touches seeded results (allowed between versions, per the 2026-11-28 seed
  decision) and the rate rules (new things are added, not written over, per "Adding things to random pools").

Option B: a runtime table the engines read, with no generated copies of the pool.
- The converter and the Doom mod read WeaponValues.txt (or a trimmed export) directly instead of a generated C#/ZScript
  table. Fully automatic, but the loot markers carry an index into a table today, and indexes would have to stay stable
  across versions or be replaced by (kind, seed) rolls resolved in Doom. Bigger change to converter and mod.

Option C: keep generation but add a check. A test (build step or a test in the test procedure) that fails when a gun
class listed in WeaponValues is absent from a pool it should be in, or when a gun class exists in our mod directories
and not in WeaponValues. Does not make it automatic, but turns the oversight into a failing check. Cheap, and works
with A or B.

Whatever is chosen, rarity needs one stated rule across sources (today three models, section 3), and the owner decides
whether monster drops and treasure piles should roll guns from the list at all. Those two sources have no gun path in
our code, so "automatic" there would be new code (a hook in DoomerfallDrops/loot, or a Doom-side drop hook), not a list
change. Per the pillars (Daggerfall rolls loot, Doom owns the equipped gun), the Daggerfall-side roll is the natural
place.

## Rules checked

- `gamedesign.md` 104-113 ("Adding things to random pools"): new things are added to existing random systems, never
  written over, and given a stated rate target. Latitude on how.
- `gamedesign/decisions/20261206-inbox-triage-batch-b.md` B7: the new rifles should appear in stock-Doom shops and
  dungeon loot (follow-up card needed). B6: the Heavy Rifle is added as a rare option, not replacing Marksman pickups.
- `decisions/20261126-shop-proposal-owner.md`: if guns are on, shops sell them by tier.
- `decisions/20261201-drlax-dungeon-loot-owner.md`: dungeon permanent loot at about 66% of DRLA X rates.
- No decision found that says "every supported gun automatically appears in every source". The owner's rule in this task
  looks new, and no document records it yet.
