# Fantasy weapon inventory for "No Guns" mode (read-only research, 2026-12-04)

Scope: player-usable weapons in Walpurgis, Brutal Hexen, Schism, plus melee-only skim of DRLA and DRLAX. Tempered Arms is planned but not on disk, so it was **not inventoried**. Nothing here is design; categories are the owner's tentative brainstorm list, used for tagging only.

How it was done: class names, `Tag`, parent class and attack-state/projectile names were read from the DECORATE files. Fire/alt-fire descriptions come from the actor's own comments, the Walpurgis README, and projectile class names. Damage numbers and exact balance were **not** read, so "powerful" below means "has a ranged projectile/wave attack", not a measured strength. Sprites and sounds were not read.

Sources:
- Walpurgis: `GameMods/+Walpurgis-JT-1.0-A.pk3` (DECORATE under `actors/`), read with zipfile.
- Brutal Hexen: `GameMods/BrutalHexen/Hexen/1 BRUTAL HEXEN/BrutalHexenRPG_V8.0_beta.pk3` (the folder holds a pk3; lumps are `DECORATE.<name>`). Tags are `$TAG_*` keys; text for the vanilla ones lives in Hexen's own language lump, which is not on disk here, so vanilla display names below are from general Hexen knowledge, not read from a file.
- Schism: `GameMods/ExtractedData/Schism_097D/Actors/Weapons/Slot N/`. The Patch 0.1 folder holds fixed copies of existing weapons only (no new weapon classes).
- DRLA: `DoomRL_Arsenal_1.1.5/actors/weapons/`; DRLAX: `DRLAX_1.2b/actors/weapons/standard/`.

Legend for the "Ranged" column on melee weapons: **YES** = has a notable ranged projectile, thrown weapon, wave or beam; **minor** = reach/grapple/short wave only; **no** = none found.

---

## 1. Walpurgis (24 weapons; Hexen-based, four player classes)

Weapons are class-locked (`Inventory.ForbiddenTo` the other classes). Crux Calicus exists in `CrusaderCrux.txt` but its include is commented out in `decorate.txt`, so it is not loaded and is not counted. Tertiary fire is the Reload key in every weapon. Many weapons have upgrade/"mutation" fire modes, not all listed.

### Myrmidon (fighter)
| Class | Tag | What it does | Category | Ranged melee? |
|---|---|---|---|---|
| Queensbury | Gauntlets & Greaves | Spiked gauntlets, kicks, plus a chain lasso that drags foes (even off ledges). Also spawns a thrown "PilumTossed" and stomp effects. | Melee, unarmed | minor (grapple chain) |
| VorpalAxe | Timon's Axe | Heavy axe slashes; alt throws the axe, it returns, leeches life ("strong as heck", slow, limited range). | Melee, axe (+Throwing alt) | YES (thrown axe) |
| Gladius | Ventus Gladius | Dual-wielded gladii, fast melee; alt/charge fires cutting wind blades and a big-AOE wind burst. | Melee, short blade | YES (wind burst, big AOE) |
| HammerOfR | Hammer of Retribution | Slow, strong hammer; alt throws spectral/cluster hammers (with gravity) and ground slam sends a ground-hugging fire "rocket". Comments call it the Myrmidon's go-to ranged solution. | Melee, blunt | YES |
| Bardiche | Bardiche Alastor | Very long reach polearm that is a talking cursed spirit; necromantic abilities, shrapnel/spike/ghost effects. | Melee, polearm | likely YES (shrapnel/ghost spawns; not traced in detail) |
| QuietusX | Sword of Aurelius Quietus | Greatsword; swings gain speed and power the longer you swing; torpedo and "chibi blast" projectiles. | Melee, long blade | YES (torpedo) |

### Crusader (cleric)
| Class | Tag | What it does | Category | Ranged melee? |
|---|---|---|---|---|
| CrusaderMace | Mace & Shield | Mace with a heater shield: stun, reflect projectiles, smite; `MaceBlast` shockwave. Deliberately the weakest. | Melee, blunt | minor (MaceBlast, wall finder) |
| Lightbringer | The Lightbringer | Wand: searing light blasts, fire pulses, deployable Prism Shards that boost blasts. | Staves and Wands | n/a |
| SturmSpear | Sturm Spear | Longspear; storm-lightning prayer circle; creates flying duplicate spears that hunt foes. | Melee, polearm | YES (flying partisans) |
| FireStormFont | Firestorm Font | Blessed fire font: sticky flame up close, firebolts that erupt in pyroclasmic waves, fire barrier. | Magical Devices vs Staves and Wands: fits two (a "font" artifact that mainly shoots fire) | n/a |
| Heavensever | Heavensever | Starmetal arming sword tied to the "warp dimension"; slashes, shield, ghost-blade multishots, portal lasers. | Melee, long blade | YES (ghost blades, portal laser) |
| StarHammer | Aria Alcyone's Hammer | Holy hammer: force blast, comets, rockets, flame pillars, vortex. Slot 4. | Melee, blunt | YES (force blast, comet, rockets) |

### Magister (mage). Spells are cast from the hands; the README ties each school to a tome ("with a tome of Fulgur to aid in focus"). No held weapon sprite is described, so these sit between Magical Devices and Staves and Wands.
| Class | Tag | What it does | Category |
|---|---|---|---|
| VisExpello | Vis Expello | Magic-missile style force: long-range blasts and short-range bursts, cheap mana. | Magical Devices (tome/hands) or Staves and Wands: fits two |
| Algor | Algor | Ice: hail storm, high-velocity icicles, flash-freeze ice pillars. | same as above |
| Aestus | Aestus | Fire: firebolts, magma balls, fire whips. | same |
| Fulgur | Fulgur | Lightning: streams, plasma balls, mini thunderclouds. | same |
| LapisFlos | Lapis Flos | Stone: boulders, stalagmites, obelisks (compared to "four catapults"). | same |
| Agnus | Agnus Abyssus | Ram-headed archmage staff firing purple hellfire. Pieces drop as `AgnusPiece1-3`. | Staves and Wands |

### Druidess (druid)
| Class | Tag | What it does | Category | Ranged melee? |
|---|---|---|---|---|
| Baselard | Baselards | Fast stabbing daggers (poison sap); alt throws knives (`DaggerTossed`, wind blades). | Melee, short blade + Throwing: fits two | YES (thrown knives) |
| DogMode | Warg Transformation | Lupin Charm: shapeshift into a frost warg; claws, slams, ice cones, lunge, ground fissures. | Melee, exotic (transformation) | YES (ice daggers, rock smasher, ice cone) |
| DagonsCane | Dagon's Cane | Water: pressurised blasts, geysers at the foe's feet, charge/surf. | Staves and Wands | n/a |
| Hebiko | Hebiko Sceptre | Spectral acid snakes, venom clouds, hypnosis. | Staves and Wands | n/a |
| DryadMode | Dryad Transformation | Protean Seed becomes a staff and you become bark: briar patches, seeking stalks, acid-spitting plants. | Melee/Exotic vs Staves and Wands: fits two (a transformation that fires plants) | n/a |
| Ichival | The Ichival | Divine **bow**, charge shots, zoom, light arrows, comets. | Archery | n/a |

### Walpurgis throwable inventory items (not weapons; Hexen "flechette" slot)
`flechettes.txt` / `NewItems.txt`. Alchemical or magical, no gunpowder:
- Flaming flechette flask: thrown, explodes in napalm (Myrmidon only).
- Holy flask: thrown, holy fire, stuns.
- Proximity mine: placed, detonates in hellfire.
- Locust flask: swarm of flesh-eating locusts.
- Time Bomb (`SuperTimeBomb`, purple hellfire).
- Also `Wand of Hitscan` and `Estus Flask` (healing) items.
Categories: Throwing and Explosives (non-gunpowder). These are consumables, not weapon slots.

### Walpurgis dependencies and standalone friction
- Player-class scripting: four custom classes (`MyrmidonPlayer`, `CrusaderPlayer`, `MagisterPlayer`, `DruidPlayer`) in `*player.txt`; every weapon has `Inventory.ForbiddenTo` for the other three. The `addplayerclass` lines are commented out in `keyconf.txt`, but `ForbiddenTo` still ties each weapon to its class unless removed or the class is used.
- Mana: custom ammo `Mana1W`/`Mana2W` (not Hexen mana); weapons use `AmmoUse` against those, "Mana capacity" is a per-class stat.
- Upgrade/mutation system (`UpgradeBar` tokens, `UPG*` sprites, `RPGMode.txt`, `stats.zs`), so weapons level up and gain modes; much code references those tokens.
- HUD: README says Alternate HUD and other custom HUDs are incompatible; ZScript status bars (`zscript/statusbars/`), `fullhudmenu.zs`, `powerups.zs`, stat fonts, `StepEventHandler`.
- Needs the Reload key bound (tertiary fire). Also inventory quick-bind items (`KEYCONF`).
- Heavy Hexen assumption: many classes derive from Hexen actors (`Replaces FWeapAxe` style comments, `CWeapMace`), Hexen monsters/items replaced (`monstersmain/doom/heretic.txt`). The files `Spawners.txt` and `bosschanges.txt` rewire game spawns. Weapon definitions themselves are plain DECORATE and portable.
- No firearms or gunpowder weapons.

---

## 2. Brutal Hexen v8.0 beta (19 weapons; Hexen-based, three classes: BrutalWarrior, BrutalCleric, BrutalMage)

Fighter/cleric melee weapons carry a shield/block alt-fire (`ShieldDefense`), and most have a "Hold"/special attack that fires a tremor or slash blast (names: `AxeTremorBlast`, `SwordPowerSlash1`, `GemMaceFX`, `CMaceTremorBlast`, `ScytheTremorBlast`, `CEonTremorBlast`, `SuperHammerFX`, `QuietusRazors`). I did not trace damage. Items marked CHEATNOTWEAPON are slot-1 variants (found as pickups).

| Class | Tag (key -> name) | What it does | Category | Ranged melee? |
|---|---|---|---|---|
| BattleAxe | `$TAG_FWEAPAXE` (Timon's Axe) | Axe combos with fists/kicks; alt = shield defense; ground tremor blast on special attack. | Melee, axe | YES (AxeTremorBlast) |
| MagicSword | "Ethereal Sword" | Sword combos, shield alt, power slash wave. | Melee, long blade | YES (SwordPowerSlash) |
| GemMace | "Gem Mace" | Mace combos, `GemMaceFX` projectiles. | Melee, blunt | YES |
| BattleHammer | `$TAG_FWEAPHAMMER` (Hammer of Retribution) | Slow hammer, charge ("ChargingHammer"), `SuperHammerFX`; uses red/green mana. | Melee, blunt | YES |
| TheQuietus | `$TAG_FWEAPQUIETUS` (Quietus) | Sword, alt/hold fires `QuietusRazors`/`SuperQuietusRazors` razor beams; uses blue+green mana. Pieces `QuietusPiece1-3`. | Melee, long blade | YES (razors) |
| ThunderCrossbow | "Lightning Crossbow" | Crossbow firing `ThunderArrow` (fast projectile); fire and alt both fire; blue mana. | **Archery** | n/a |
| BattleMace | `$TAG_CWEAPMACE` (Mace of Contrition) | Cleric mace, shield alt, tremor blast. | Melee, blunt | YES (CMaceTremorBlast) |
| ClericScythe | "Super Scythe" | Scythe combos, shield alt, tremor blast. | Melee, polearm/scythe (also fits Exotic) | YES |
| EonMace | `$TAG_CWEAPMACE` | Mace variant ("Eon"), tremor blast. | Melee, blunt | YES |
| ClericStaff | `$TAG_CWEAPSTAFF` (Serpent Staff) | Drains life; `SerpentStaffFX1/2` serpent bolts; ash bolt/cloud; green mana. | Staves and Wands | n/a |
| Firestorm | `$TAG_CWEAPFLAME` (Firestorm) | Fire bolts (`FirestormFX`, `StormDartTracer`); red and blue mana. | Staves and Wands vs Magical Devices: fits two | n/a |
| Wraithverge | `$TAG_CWEAPWRAITHVERGE` | Holy spirits (`BrutalHolySpirit`), dart tracer; blue and green mana. Pieces `WraithvergePiece1-3`. | Staves and Wands | n/a |
| SapphireWand | "Sapphire Wand" | Mage wand with shield alt, `SapphireTracer` shot, and melee power-slash trails. | Staves and Wands (plus melee strike) | n/a |
| EkaniteWand | "Sapphire Wand" (shared tag; green variant) | Same pattern, green particles, `EWandPowerSlash`. | Staves and Wands | n/a |
| SardonyxWand | "Sapphire Wand" tag; "Fire Wand" key exists | Red variant, `SardonyxTracer`, `FForceLightningFX`. | Staves and Wands | n/a |
| FrostBite | (Frost Shards) | Ice missile (`MageIceMissile`), ice whirlwind, chunk stun; also fire trap. | Staves and Wands vs Magical Devices: fits two | n/a |
| MWeapAOD | (Arc of Death) | Lightning (`MageLightvoltTracer`). | Staves and Wands | n/a |
| MWeapBloodViper | (Bloodscourge) | Blood Viper staff: homing fireball-ish bolts (`MageStaffFX9`), tracer. Pieces `MBloodViperPiece1-3`. | Staves and Wands | n/a |
| FighterNormalTorch / Cleric / Mage | "Torch" | Burning torch, uses `TorchFuel`, slot 0, not a real weapon (CHEATNOTWEAPON). | Melee, exotic/improvised; fits none cleanly | no |

Also in Brutal Hexen: fatality/execution system, kicks, crafting items (`CraftingItems`, `TAG_ITEMFLECHBOTTLE` "Empty Flechette", sand/water flechettes), potions, mana batteries. The Hexen flechette (thrown flask) exists as inventory items but was not inventoried in detail.

### Brutal Hexen dependencies and standalone friction
- Heavy ACS RPG system (`ACS/RPGSTUFF`, ~90 KB source) with `ActionTaker`, `ThirdAttackCombo1/2`, `ChargingHammer`, player token items; weapons call `CallACS`/`ACS_NamedExecuteAlways`.
- Hexen-only class chain: `BrutalWarrior : FighterPlayer`, `BrutalCleric : ClericPlayer`, `BrutalMage : MagePlayer`; weapons derive from `FighterWeapon/ClericWeapon/MageWeapon` and replace Hexen actors.
- Hexen mana types renamed (`Blue_Mana`, `Green_Mana`, `Red_Mana`, `Z_Mana`).
- SBARINFO status bar, MENUDEF options, GLDEFS, MODELDEF/VOXELDEF; installation order requires `hexen_gz` and Hexen64 music packs and `HEXEN.WAD`.
- No firearms or gunpowder weapons.

---

## 3. Schism 097D (plus Patch 0.1) (about 75 weapon classes; mostly guns)

Schism is a Brutal Doom derivative with Heretic/Hexen-flavored classes. `KEYCONF` (`clearplayerclasses`) installs four classes: `Schism_Ranger`, `Schism_Paladin`, `Sorcerer`, `Schism_Corvus`. It is overwhelmingly firearms/sci-fi (pistol, SMGs, shotguns, rifles, minigun, rocket and grenade launchers, plasma, railgun, tesla, BFG 9k/10k, Unmaker, flamethrower, sniper/bolt rifles, `HitlersBuzzsaw` MP40 variant). Those are excluded below. Non-gun weapons only:

| Class | Tag | What it does | Category | Ranged melee? |
|---|---|---|---|---|
| Melee_Attacks | Fists | Punch, kick, slide/air kick. Ranger/default. | Melee, unarmed | no |
| Berserker_Melee_Attacks | `$TAG_FWEAPFIST` | Paladin brawler: grabs, smashes, stomps, throws monsters; uses `Zeal`/`Rage`. | Melee, unarmed | minor (thrown enemies, shield attack) |
| Schism_NecroGauntlets | `$TAG_GAUNTLETS` (Gauntlets of the Necromancer) | Heretic gauntlets reworked: life drain punch, plus cast fireball, lightning, curse, resurrect, ice shards (`CastFireball`, `CastLightning`, `Schism_Resurrector`). | Melee unarmed + Magical Devices: fits two | YES (casts) |
| Archmagegloves | `$TAG_GAUNTLETS` | Heretic powered gauntlets (minotaur fireball `MinotaurFX2`). Not in the `setslot` list, so possibly unused. | Melee unarmed (uncertain) | minor |
| BrutalAxe | Axe | Axe combos; alt throws `ThrowedAxe`/`ThrowedAxeStrong`. | Melee, axe (+Throwing alt) | YES |
| BattleAxe | Battle Axe | Axe and shield; shield bash, shock strike, thrown `ThrowedTimonsAxe` that returns. | Melee, axe | YES |
| DualBattleAxe | `$TAG_FWEAPFIST` | Two axes; `AxeGreatWave`, flying/weaving/lightning axes that return. | Melee, axe | YES |
| MageDagger | Ritual Dagger | Dagger lunge/swing. Sorcerer/Corvus slot 1. | Melee, short blade | no |
| MageMeleeStaff | `$TAG_STAFF` | Heretic staff: melee strikes, kicks, `PoweredStaffStrike` when powered. | Melee, blunt (quarterstaff) | minor |
| Schism_Sickle | `$TAG_FWEAPFIST` | Sickle based on shield/axe set; shock strike. | Melee, exotic or short blade: fits two | no |
| TheQuietus | `$TAG_FWEAPQUIETUS` | Hexen sword: swings, lunge, `QuietusRazors`/`SuperQuietusRazors`. Paladin start item. | Melee, long blade | YES |
| VorpalBlade | `$TAG_FWEAPFIST` | Sword set; `VorpalRazor` waves, plasma particles. | Melee, long blade | YES |
| Arrancadora | (file "HAMMER") | Hammer: `HammerSonicBoom`, `BoulderConjurer`, `VolcanicRift`, `HammerPowerWave`, stomp. Paladin start item. | Melee, blunt | YES |
| BrutalFireMace | (Firemace) | Heretic firemace: lobbed fire balls (`FireMaceLobBall`, remote, stomper, power balls), plus `CannonBallPunch` melee. | Staves and Wands / Melee blunt: fits two | YES |
| Chain_saw | Chainsaw | Chainsaw, colored variants. | Melee, exotic | no |
| Schism_GoldenWand | `$TAG_GOLDWAND` | Heretic gold wand (replaces `GoldWand`), powered version. Corvus start item. | Staves and Wands | n/a |
| BrutalPhoenixRod | (Phoenix Rod) | Phoenix missiles, rolling thunder; hold alt. | Staves and Wands | n/a |
| BrutalHellStaff | `$TAG_SKULLROD` | Hellstaff: skull/blood scourge missiles, lasers, zoom. | Staves and Wands | n/a |
| BrutalDragonClaw | `$TAG_BLASTER` | Heretic Dragon Claw: blaster tracers, smart plasma balls, stun balls. | Staves and Wands vs Magical Devices; reads as sci-fi blaster: fits two | n/a |
| Piromancy | (none) | Sorcerer fire spell set: fireballs, fire arrow/bolt/spear, onager, wall of fire, "Purgatory". Hold-to-select spells; `BrutalBlueMana`. | Magical Devices (hand-cast spell set); fits none cleanly | n/a |
| Stormcast | (none) | Lightning set: bolts, ball lightning, chain lightning, "Morgenstern". Slot 3. | same | n/a |
| Frostmancy | (none) | Ice set: frostballs, ice spear/spike/orb/wall, blizzard, blink. Slot 4. | same | n/a |
| Runecraft | (none) | Runes: proximity runes, black sun, heptagram, shield, familiars, blink, grenade-like rune. Slot 5. | same | n/a |
| Schism_Geomancy | (none) | Earth set: boulders, earth spikes, stalactites, earth wall (in `Decorate.Geomancy`). Slot 3, Sorcerer only. | same | n/a |
| Schism_Crossbow | `$TAG_CROSSBOW` (Ethereal Crossbow) | Heretic crossbow, magic bolts (`Schism_EtherealBolt`, powered); also spell side effects. | **Archery** (magic bolts) | n/a |
| DV_Crossbow | (none) | Brutal-Doom-style crossbow: normal, killer and portal-vaporizer bolts, blink bolt. Reload. Slot 5. | **Archery** | n/a |
| Belcher | (Belcher Cannon) | Heretic firemace turned cannon: spike balls, cannonballs, fireballs, shrapnel; Corvus only. | Contraptions (cannon; cannonball is gunpowder-era) | n/a |

Throwing slot 0 (anachronistic): `HandGrenades` (frag), `Freezenades` (cryo grenades), `HandFreezebot` (thrown freeze robot), `NukeLauncher` (nuke rocket). These are modern/sci-fi, not usable in an Elder Scrolls setting.

### Schism dependencies and standalone friction
- Player classes: `clearplayerclasses` + four `addplayerclass`; weapons use `Inventory.RestrictedTo/ForbiddenTo` Corvus/Paladin/Sorcerer/Ranger (for example Belcher, Geomancy). `Schism_BasePlayerClass` start items include ammo for everything, the `IsPlayer` token, `Zeal`/`Rage` resources (Paladin), `BrutalBlueMana/GreenMana` (Sorcerer).
- Built on `BrutalWeapon`/`Schism_BaseWeapon` (Brutal Doom base, `WeaponBase.dec`), with kick/taunt/reload/unload tokens inside the `Ready` state of every weapon (`Kicking`, `Taunting`, `Unloading`). Many ACS support scripts (`FORWEAPN.acs`, `COMMANDS.acs`, `SCOUTER.acs`, `REALISM.acs`).
- Custom `SBARINFO`/HUD (`Textures.HUD`), MENUDEF, KEYCONF "puke" script numbers for kick, reload, grenade, spell select. Executions (`Player/Executions.txt`).
- Spell weapons use a quick-spell/"Select Spell Type" scheme driven by `puke` numbers.
- Strong theming conflicts: guns, Nazi enemies (`NaziShield`, Nazi spawner in the patch), BFG, nukes. Only the Heretic/Hexen-style and melee weapons above are fantasy-compatible.
- Patch 0.1 only edits weapons already listed (NecroGauntlets, Mage staff, GoldWand, Crossbow, DragonClaw, PhoenixRod, HellStaff, etc.) and adds monsters/spawners.

---

## 4. DRLA 1.1.5 and DRLAX 1.2b: melee weapons only

All are `+MELEEWEAPON`. Nothing fantasy-flavored besides "Unarmed".
| Mod | Class | Tag | What it does | Category | Ranged? |
|---|---|---|---|---|---|
| DRLA, DRLAX | `RLFist` file `Fist.txt` (same in both) | Unarmed | Punches. | Melee, unarmed | no |
| DRLA | RLChainsaw | Chainsaw | `A_Saw` melee. | Melee, exotic | no |
| DRLA | RLPiercingChainsaw | Nanoedge Chainsaw | Chainsaw variant. | Melee, exotic (sci-fi) | no |
| DRLA | RLDoubleChainsaw | Double Chainsaw | Double-bladed chainsaw. | Melee, exotic | no |
| DRLA | RLEnergysaw | Energysaw | Energy blade (uses Cell ammo). | Melee, exotic (sci-fi) | no |
| DRLA | RLRipper | Ripper | Blade-launcher-style melee saw. | Melee, exotic | no |
DRLAX adds no other melee weapon; its weapon folder contains only the Fist (its new content is classes, monsters, ZScript forms). No knives, swords, axes or hammers in either mod. `RLJackhammer` (shotgun, not melee) is not counted.

---

## 5. Flags

### Melee weapons with a powerful ranged attack (owner plans a defense bonus for melee weapons WITHOUT one)
Nearly every fantasy melee weapon has one. Count: **YES** for Walpurgis VorpalAxe, Gladius, HammerOfR, QuietusX, SturmSpear, Heavensever, StarHammer, Baselard, DogMode (9 of 13 melee entries; Bardiche likely YES), all 8 Brutal Hexen weapons, Schism NecroGauntlets, BrutalAxe, BattleAxe, DualBattleAxe, Quietus, VorpalBlade, Arrancadora, FireMace. 

Melee weapons with **no or only minor** ranged attack (candidates for the bonus):
- Walpurgis: Queensbury (grapple chain), Mace & Shield (MaceBlast only), possibly Bardiche (unverified).
- Schism: Fists, Berserker brawler, Archmagegloves, Ritual Dagger, Mage Melee Staff, Sickle, Chainsaw.
- DRLA/X: Fist, all five chainsaw/energysaw/ripper weapons.
- Brutal Hexen: none; the Torch is not a real weapon.

Caveat: the Brutal Hexen and Walpurgis "tremor/blast" attacks were identified by projectile names, not damage. Some may be small.

### Anachronistic for an Elder Scrolls setting
- Walpurgis: none among weapons (the quietus torpedo sprite is from BulletEye but is a magic effect).
- Brutal Hexen: none.
- Schism: all guns, grenades, BFG, railgun, tesla, plasma, flamethrower tech, nuke launcher, Unmaker, Freezebot, Belcher's cannonballs (gunpowder-era), the `HitlersBuzzsaw`/MP40, Heretic Dragon Claw (reads as an energy blaster), `Schism_BoltRifle`/sniper rifles (guns that happen to use bolts).
- DRLA: Nanoedge Chainsaw, Energysaw (sci-fi); all non-melee weapons are guns.

---

## 6. Counts

Unit: one weapon entry per class listed above (variants counted separately). Primary category used; ambiguous ones noted in parentheses. Throwing and non-gunpowder Explosives have no weapon entries; they exist only as consumable items.

| Category | Walpurgis | Brutal Hexen | Schism (non-gun) | DRLA/X | Total |
|---|---|---|---|---|---|
| Archery | 1 (Ichival) | 1 (Thunder Crossbow) | 2 (Ethereal Crossbow, DV Crossbow) | 0 | **4** |
| Throwing | 0 weapons (Baselard alt; 4 flasks + time bomb as items) | 0 | 0 non-anachronistic (grenades are modern) | 0 | **0** (thrown alt-fires on 4 melee weapons) |
| Staves and Wands | 4 (Lightbringer, Dagon's Cane, Hebiko, Agnus) | 7 (Serpent Staff, Wraithverge, Bloodscourge, Arc of Death, 3 wands) | 3 (Gold Wand, Phoenix Rod, Hellstaff) + Dragon Claw (ambiguous) | 0 | **14** (+1 ambiguous) |
| Magical Devices (tomes, hand-cast spell sets, fonts) | 5 Magister tomes/hands (+Firestorm Font) | 0 | 5 hand-cast sets (Piromancy, Stormcast, Frostmancy, Runecraft, Geomancy) (+Necro Gauntlets) | 0 | **10** (+2 ambiguous) |
| Ambiguous staff/device | Firestorm Font, Dryad form | Firestorm, Frostbite | Dragon Claw, FireMace | 0 | 6 |
| Melee, unarmed | 1 (Queensbury) | 0 | 2-3 (Fists, Berserker, Archmagegloves) | 1 (Fist) | 4-5 |
| Melee, short blade | 2 (Gladius, Baselard) | 0 | 2 (Ritual Dagger, Sickle) | 0 | 4 |
| Melee, long blade | 2 (QuietusX, Heavensever) | 2 (Sword, Quietus) | 2 (Quietus, Vorpal Blade) | 0 | 6 |
| Melee, axe | 1 (Vorpal Axe) | 1 (Battle Axe) | 3 (Axe, Battle Axe, Dual Battle Axe) | 0 | 5 |
| Melee, blunt | 3 (Hammer of Retribution, Mace & Shield, Star Hammer) | 4 (Gem Mace, Battle Hammer, Battle Mace, Eon Mace) | 2 (Arrancadora, Mage Melee Staff) | 0 | 9 |
| Melee, polearm | 2 (Bardiche, Sturm Spear) | 1 (Super Scythe) | 0 | 0 | 3 |
| Melee, exotic | 2 (Warg form, Dryad form) | 1 (Torch) | 1 (Chainsaw) | 5 (4 saw/blade types + Ripper counted once) | 9 |
| Contraptions | 0 | 0 | 1 (Belcher; also anachronistic) | 0 | 1 |
| Explosives (non-gunpowder) | 0 weapons (5 consumable items) | 0 | 0 | 0 | 0 |
| **Total entries** | **24** | **19** | **~30 non-gun (plus about 45 firearm classes, excluded)** | **6** | **~79** |

(The Melee row totals ≈ 41 including variants; this inventory counts Chainsaw once in Schism and DRLA separately because they are different actors.)

Per mod, in one line:
- Walpurgis 24: 13 melee-ish, 5 tome/hand casters, 4 staves, 1 bow, 1 ambiguous font.
- Brutal Hexen 19: 9 melee/improvised, 7 staves/wands, 2 ambiguous, 1 crossbow.
- Schism ~30 non-gun: 13 melee, 5 spell sets, 3 staves/wands (+claw), 2 crossbows, 1 contraption, plus gauntlets/ambiguous.
- DRLA/X 6: all melee, all exotic/sci-fi except the Fist.

### Thin
- **Archery: confirmed very thin.** Only 4 across everything: one actual bow (Walpurgis Ichival), two crossbows from Heretic/Brutal lineage (one is magic "Ethereal" bolts), and Brutal Hexen's Lightning Crossbow (a mana crossbow). No short bow, long bow, or ordinary arrow weapon exists in Brutal Hexen or Schism; DRLA has none. All four are Hexen/Heretic-derived and class-locked.
- **Throwing: zero dedicated weapons.** Thrown attacks exist only as alt-fires on melee weapons (Vorpal Axe, Baselards, Brutal Axe, Battle Axe, Dual Axe, Hammer of Retribution) and as Walpurgis/Hexen flask-type consumable items. No throwing-knife-only or javelin-only weapon.
- **Explosives non-gunpowder: only consumable items** (Walpurgis flasks and mine, Hexen flechettes), not weapons.
- **Contraptions: one, and it fires cannonballs.** Nothing mechanical like a siege device, clockwork or spring trap launcher.
- **Polearms (3) and short blades (4)** are thin; **unarmed** has 4-5 but with weak ranged.

### Crowded
- **Staves, wands and spell casters are crowded**: about 14 staves/wands, 10 tome/spell-set casters, and 6 ambiguous, so roughly **30 projectile-magic weapons** against 4 bows and 0 throwers. The owner's suspicion is confirmed. Elemental schools overlap: fire (Aestus, Piromancy, Firestorm, Firestorm Font, Phoenix Rod, Fire Mace, Sardonyx), ice (Algor, Frostmancy, Frostbite, Dog form), lightning (Fulgur, Stormcast, Arc of Death, Ekanite), earth (Lapis Flos, Geomancy), holy (Lightbringer, Wraithverge, Star Hammer).
- **Blunt (9) and axes (5)** are decently covered. Many have near-duplicate versions across mods (Hammer of Retribution, Quietus, Timon's Axe, Mace of Contrition, Firestorm, Wraithverge each appear in both Walpurgis and Brutal Hexen or Schism).

### Not inventoried
- Tempered Arms (not on disk).
- Brutal Hexen flechettes/flasks as thrown items (the files exist; only noted).
- Weapon damage values and per-fire-mode mana costs (not read).
- Monster attacks (out of scope).
