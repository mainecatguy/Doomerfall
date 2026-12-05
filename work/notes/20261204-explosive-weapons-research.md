# Explosive weapons research (2026-12-04)

Owner request: the game is short on explosive weapons. Wanted: weird, fun ones, especially a man-portable "giant anti-aircraft
gun firing small tank shells". Research only; nothing built, nothing downloaded. Licensing is the owner's call; each entry
says only what the source states. Items marked (unverified) came from search summaries or a page I could not read in full.

## 1. What we already have

Skill mapping (from `mods/doomerfall/src/zscript/DoomerfallWeaponCategory.zs`): a gun is **Explosives** (Daggerfall skill slot 6)
when its ammo is or descends from RocketAmmo. DRLA has no explosive token, so ammo decides. Precedence is
Unarmed > Melee > Pistol > Explosive > Energy > Shotgun > Precision > Automatic; Rifles are a Doomerfall tag.
Owner rule (2026-11-26): chainguns, miniguns and autocannons are Automatics, not Explosives.

DRLA 1.1.5 guns that load RocketAmmo (tier = DRLA folder; found by grepping `GameMods/ExtractedData/DoomRL_Arsenal_1.1.5/actors/weapons`):

| Tier folder | Weapons (rocket-fed) |
|---|---|
| standard | Rocket Launcher |
| basic | Micro Launcher (faster, 2/3 damage rockets), Shrapnel Cannon (fires casing fragments; ammo2 RocketAmmo), Flamethrower |
| advanced | Grenade Launcher, Mini-Missile Pistol, Tactical Rocket Launcher |
| master | Cluster Bomb Launcher, Incineration Device Launcher, Infusion Launcher, Laser Pulse Launcher |
| exotic | Missile Launcher (multi-missile, bigger radius, slower), Napalm Launcher |
| legendary | Hurricane Cannon (rapid-fire rocket launcher, fire rate ramps up), Duke 2 Rifle (owner lean: Energy), Reality Distortion Array |
| unique | Direct Hit, MIRV Launcher (mech-ripped missile barrage, huge ammo use), Revenant's Launcher, Triad Cannon, Unknown Herald, Marathon Assault Rifle, Widowmaker SMG |

Mentioned in decisions: Mother-in-Law is Explosives (decisions 2026-12-03). DRLAX 1.2b adds no weapons (only a Fist file in
`actors/weapons/standard`). DRLA also has a Nano Manufacture rocket/missile/napalm launcher set (master/nanomachic; owner list says these are Energy-style
recharge guns, not checked further).

**Closest thing we already have to the AA gun: DRLA Autocannon** (`actors/weapons/master/misc/Autocannon.txt`, master tier).
Its PDA text: a single high-velocity shot with a heavily damaging area of effect. In the code it is `A_FireBullets` (damage 150,
no random) whose puff `RLAutocannonPuff` does `A_Explode(128,128)`. It is fed from `RLAutocannonClip` with Clip (bullet) reserve, so under the owner rule it is an
**Automatic**, even though it behaves as an explosive shell gun. Single shot per trigger pull, not rapid.
Hurricane Cannon (legendary) is the rapid-fire rocket gun.

Schism 097D (`GameMods/Schism_097D.pk3`, extracted copy `GameMods/ExtractedData/Schism_097D`): a Brutal Doom-derived monster/gameplay
pack. Explosive weapons in `Actors/Weapons`: Rocket Launcher, Grenade Launcher (GrenadeLaunch.txt), Advanced Missile Launcher
(AMLRounds), Hellish Missile Launcher (Slot 8, homing mini hell rockets), Nuke Launcher and Grenades (Slot 0), and `Explosives.txt`
(Rocket2 with damage 300, SeekerRocket2, backblast). They are Schism's own player weapons, not used for Doomerfall guns as far as I could tell
(I did not check the mods/ folder for how Schism weapons are used; Schism content is mainly monsters). Treat as available
resource, tier unknown.

Walpurgis (`GameMods/+Walpurgis-JT-1.0-A.pk3`): a fantasy Hexen overhaul (Crusader, Myrmidon, Magister classes, maces, axes, spells).
No cannons, grenades or explosive guns found by file name. Colourful Hell (`GameMods/ColourfulHell_1_04.pk3`): monster recolour mod only
(`decorate/` holds monsters), no weapons.

## 2. Candidates

Tier guidance: common/uncommon/rare mapped loosely from DRLA tiers (basic/advanced = common-uncommon, master/exotic = uncommon-rare, legendary/unique = rare). Suggestions only.
Realm667 pages show a preview image for each weapon at `https://www.realm667.com/images/content/repository/armory/<name>.png`.
Realm667 states no license on the pages I read; they offer archives only. Formats: Realm667 armory is DECORATE (some updates ZScript).

### 2.1 Realm667 armory (all DECORATE unless noted)

| Weapon | Author | What it does | Suggested tier | Preview | Sounds | AA-gun fit |
|---|---|---|---|---|---|---|
| Hellstorm Cannon (class 6, ImpactGrenade ammo) | Ghastly_dragon | Fires a spread cluster of impact grenades, each half a rocket's power, cluster four times the yield; reloads after every shot; misfire can kill the user. Idea: Fallout 3 Experimental MIRV. Updated 2020-09-01. | rare | https://www.realm667.com/images/content/repository/armory/HellstormCannon.png | Epic Games, The Funktasm; sprites Eriance, KDiZD Team | Medium: heavy, comical, a barrage. Burst, not belt-fed. |
| Auto Cannon | BFGMajorMike (DECORATE, sprite edit); original sprites Martinez2098; casings SmoothDoom | Hand-held version of the US Marine ship autocannon. Per forum thread it is a **hitscan** shell weapon (ammo: Shells), a shotgun-like spread; no explosion. | uncommon | https://www.realm667.com/images/content/repository/armory/AutoCannon.png | Pump-action shotgun sound from page 4 of the Armory (reused, "overused" per a commenter) | Name fits, behaviour does not (not explosive). Thread: https://www.realm667.com/forum/closed-submissions/1867-auto-cannon-submission |
| Super Grenade Launcher | BFGMajorMike | No reload, fast fire, reliable, rocket-launcher damage (kills a Baron in five shots, same as rocket). Thread "Super Grenade Launcher Submission" in closed submissions. | uncommon | https://www.realm667.com/images/content/repository/armory/SuperGrenadeLauncher.png | not read | Good as a fast shell lobber; closest rapid explosive gun in the armory. |
| Flak Cannon | DavidN (DECORATE, GLDefs, sprites), PillowBlaster sprites, Mr. Guncaster redraw | UT-style: hitscan blast plus random rebounding flak projectiles that hit around corners. Uses FlakAmmo. | uncommon | https://www.realm667.com/images/content/repository/armory/FlakCannon.png (thread sprites: http://www.teamouse.net/games/doom/FKGNA0.png) | id Software and DavidN, converted to OGG; no license stated in the post | High on the "flak" name, low on size. Thread: https://www.realm667.com/forum/closed-submissions/909-submission-flak-cannon |
| Trident Tri-Launcher | Captain Toenail | Three erratic missiles at once, weaker than a rocket launcher. Offshoot of a UAC Revenant shoulder cannon (page lore). | uncommon | https://www.realm667.com/images/content/repository/armory/TridentTriLauncher.png | not read | Medium. |
| Sticky Bomb Launcher | DeVloek | Bombs stick to walls, ceilings and monsters; altfire detonates all. Defusable. ZSCRIPT file lets modders change sticking, timers, chains. | uncommon-rare | https://www.realm667.com/images/content/repository/armory/StickyBombLauncher.png | not read | Low, but a fun, different explosive. |
| Prox Launcher (class 6, ProxMines ammo) | Ghastly_dragon | Quake 3 Team Arena proximity mine launcher with altfire. | uncommon | https://www.realm667.com/images/content/repository/armory/ProxLauncher.png | not read | Low. |
| Skull Rocket Launcher | TheDoomedArchvile | Uses living Lost Souls as ammo; small fast homing rockets plus a big rocket that releases mini-rockets; homing wobbles. | rare | https://www.realm667.com/images/content/repository/armory/SkullRocketLauncher.png | not read | Low; very "weird and fun". |
| ThermoNuker | DeVloek | Thermonuclear fireballs; altfire cycles 3 power levels (rate vs damage, area, hydrogen use). | rare | https://www.realm667.com/images/content/repository/armory/ThermoNuker.png | not read | Low. |
| Nuclear Missile Launcher | Xim | Nuke launcher (no description on page). | rare | https://www.realm667.com/images/content/repository/armory/NuclearMissile.png | not read | Low. |
| Devastator (class 7, Cell ammo) | BFGMajorMike; code Amuscaria, Gothic | Duke/Demon Eclipse style, listed as projectile plus melee, cell-fed (so Energy by our rule). Sounds: Doom 3, Doom 64, Strife, Amuscaria. No license statement. | n/a (Energy) | https://www.realm667.com/images/content/repository/armory/Devastator.png | as listed | Low. |
| 40mm Grenade Launcher / M79 / M79 "Pirate Pistol" / Double Grenade Launcher / Bio Pipebomb Launcher / Explosive Super Shotgun / Rivet Gun (explosive altfire) / Frag Grenade / Pipe Bombs / M16A1 with underslung grenade | ProjectAngel / TODM / LossForWords / Ghastly_dragon / ThatOneZDoomer / Salahmander / Mor'ladim / DBJ87 / Xim / LossForWords | Standard grenade and bomb variants; M79 arcs and explodes on impact, Pirate Pistol is a sawn-off with wide blast. | common | `images/content/repository/armory/{40mmGrenadeLauncher,M79,M79PiratePistol,DoubleGrenadeLauncher,BioPipebombLauncher,ExplosiveSupershot,RivetGun,FragGrenade,PipeBombs,M16A1}.png` | not read | Low. |
| Other Sources/Styles: Deviation Dumb Missile Launcher (erratic missiles, ROTT), Heat-Seeker Launcher (homing, DBJ87), Seeker Bazooka (lolo_is_cool), Riot Nerve Gas Launcher (Deathknight), Napalm Launcher, Jackbomb (Ichor, jack-in-the-box bomb, class 7), Pyro Cannon, Tesla Cannon, Fajita Maker (three fireballs, BadMojo), Devastators (akimbo minirockets, lolo_is_cool) | various | Weird explosives from other games. | mixed | `https://www.realm667.com/images/content/repository/armory/{Deviation%20Launcher,Heat-SeekerLauncher,seekerbazooka,NerveGasLauncher,NapalmLauncher,Jackbomb,PyroCannon,teslacannon,FajitaMaker,devastators}.png` | not read | Low. |

Realm667 download pattern: `https://www.realm667.com/get/armory/<id>-<slug>` (for example Hellstorm 508, Super Grenade Launcher 1359, Auto Cannon 1317, Flak Cannon 1007, Sticky Bomb 1352).
The Realm667 site has only the two categories I listed (Doom Style, Other Sources/Styles; the generic `/repository/armory` list is 14 pages of 20); I did not review Heretic/Hexen armories.

### 2.2 Other Doom weapon resources (reading only, nothing checked in depth)

- **Hideous Destructor** (Matthew Chan; doomwiki https://doomwiki.org/wiki/Hideous_Destructor): includes the Mk. VII Brontornis, a single-shot 35mm armor-piercing incendiary "man portable cannon" that kills mid-tier monsters in one shot, plus a "blooper" grenade launcher. Closest in spirit to the AA-gun idea, but HD is a total conversion with its own ammo/encumbrance system; ModDB says it is not designed to combine with other weapon mods. Format ZScript. Rare.
- **Zero Tolerance** (doomwiki https://doomwiki.org/wiki/Zero_Tolerance_(gameplay_mod)): the Atlas ultra-velocity flak cannon, eight bouncing flak pieces (replaces the SSG). Not checked further.
- **Codename: DEMOLITIONIST** (doomwiki https://doomwiki.org/wiki/Codename:_DEMOLITIONIST): flak cannon with spread toggle. Gameplay mod, ZScript.
- **Project Brutality**, **Vehement: Weapons of Violence** (itch.io; Rotary Cannon with grenade altfire): large weapon packs, not read.
- **Searches for Oerlikon, Flakvierling, Bofors, mortar, airburst or proximity-fuse weapon mods found nothing** that is a player weapon. No existing mod matches the AA-gun brief directly.

## 3. Recommendation (best 7, AA-gun idea first)

1. **Build the AA gun from DRLA's own pieces (nothing downloaded matches).** Closest existing weapon: **DRLA Autocannon** (master) for the single huge shell with a blast, or **Hurricane Cannon** (legendary) for the belt-fed rapid-fire part. Option A: re-skin or clone Hurricane Cannon (rocket-fed so already Explosives) into a rapid "flak cannon": higher rate, small shells (smaller radius, lower damage than a rocket), airburst on proximity or short fuse, heavy recoil/slow movement. Option B: keep the Autocannon's code and change its ammo to RocketAmmo, which makes it Explosives under the current ammo rule, with a belt/drum magazine. Either is a small change in DECORATE and needs an owner call, because the owner rule says autocannons are Automatics. Needs sprites (a big drum-fed gun, e.g. a Flakvierling or Oerlikon look). Sounds borrowed from Hurricane Cannon/Autocannon.
2. **Realm667 Hellstorm Cannon** (Ghastly_dragon): cluster of impact grenades. Preview https://www.realm667.com/images/content/repository/armory/HellstormCannon.png. Rare. Closest realistic burst version of "ridiculous but cool".
3. **Realm667 Super Grenade Launcher** (BFGMajorMike): no reload, fast shells, rocket damage. Preview https://www.realm667.com/images/content/repository/armory/SuperGrenadeLauncher.png. Uncommon. Can be the shell-fed donor for the AA gun.
4. **Realm667 Sticky Bomb Launcher** (DeVloek): weird and fun, sticks to monsters. Preview https://www.realm667.com/images/content/repository/armory/StickyBombLauncher.png. Uncommon-rare. Has a ZSCRIPT file.
5. **Realm667 Skull Rocket Launcher** (TheDoomedArchvile): living Lost Souls as ammo, homing rockets. Preview https://www.realm667.com/images/content/repository/armory/SkullRocketLauncher.png. Rare. Needs a custom ammo (Lost Soul) mapped to Doomerfall ammo.
6. **Realm667 Flak Cannon** (DavidN): flak that bounces around corners. Preview https://www.realm667.com/images/content/repository/armory/FlakCannon.png. Uncommon. Mostly a shotgun-like gun with a flak name; check its category (hitscan plus flak bits, so Shotguns skill more likely).
7. **Realm667 Trident Tri-Launcher** (Captain Toenail): three erratic missiles. Preview https://www.realm667.com/images/content/repository/armory/TridentTriLauncher.png. Uncommon.
   Honourable mentions: ThermoNuker (rare, https://www.realm667.com/images/content/repository/armory/ThermoNuker.png), Jackbomb, Prox Launcher.

Not recommended: Realm667 Auto Cannon (hitscan shotgun, not explosive; shares a name only); Hideous Destructor Brontornis (needs HD's systems; useful only as a design reference).

## 4. Open points for the owner (not decided here)

- Whether the AA gun should be a new custom weapon (my lean: clone Hurricane Cannon's frame, small shells, airburst) or a reclassed Autocannon, and whether an RocketAmmo-fed autocannon would be Explosives (which conflicts with the existing "autocannons are Automatics" rule, `gamedesign/decisions/20261126-rifles-skill.md`).
- Realm667 pages state no license; the Hellstorm page says an archive download only and sounds are credited to Epic Games and The Funktasm (Unreal/third-party sounds); Flak Cannon says id Software and DavidN sounds. Owner's call.
- Sprites for a new AA gun do not exist. A big drum-fed gun would be custom art in `art/`.

## 5. Follow-up: weapons whose look suits a scrap-built, big-bore man-portable cannon (2026-12-04)

Brief (owner, via coordinator): sell it as a weird improvised gun firing man-portable tank shells, about 5 in a magazine, extremely
unwieldy (halves player speed), silly but fun. Only the sprite look matters. I viewed the Realm667 first-person preview images
(downloaded by the web tool into its own cache, not into the repo) and the local DRLA sprites. Honest finding: **no weapon in any of
these looks like a true welded-scrap AA gun.** The best are industrial "pipes, cables and a fat muzzle" or "huge plain tube" looks.
Realm667's armory has only two categories (Doom Style, Other Sources/Styles); I found no Heretic, Hexen or Strife armory category or sprite
section. Brutal Hexen (`GameMods/BrutalHexen`, fantasy) and Walpurgis, Colourful Hell, Schism and DRLAX were not viewed sprite by sprite (fantasy or monster content); Schism's launchers come from Brutal Doom lineage
and were not viewed. Sound credits for most of these Realm667 pages were not read; none states a licence on the page.
Preview base: `https://www.realm667.com/images/content/repository/armory/`; downloads `https://www.realm667.com/get/armory/<id>-<slug>`.

Ranked by fit to "big, heavy, improvised, large bore":

1. **Black Hole Generator** (Gothic; Doom Style). Preview `.../BlackHoleGenerator.png`; download id 903. Looks like a huge industrial machine wrapped in pipes, cabling and plumbing ending in one big round muzzle: the most "bolted-together contraption" of anything found. Sounds: not read.
2. **Seeker Bazooka** (lolo_is_cool; Other Sources, Duke 3D RPG). Preview `.../seekerbazooka.png`; id 240. Fat plain bore tube with a strap band, a bare-hands hold: reads as a big launcher tube. Sounds: not read (page says rocket ammo, listed hitscan).
3. **Tesla Cannon** (lolo_is_cool; Other Sources, from Blood). Preview `.../teslacannon.png`; id 252. Thick riveted tube with a wide band, heavy and old-fashioned. Sounds: not read.
4. **ThermoNuker** (DeVloek; Doom Style). Preview `.../ThermoNuker.png`; id 1378. Dark heavy body with pipes and loops of cable around a central bore; looks like plumbing on a cannon. Sounds: not read.
5. **DRLA Autocannon** (Yholl; local `GameMods/ExtractedData/DoomRL_Arsenal_1.1.5/sprites/weapons/master/misc/autocannon/AUTOA0.png`). Black cluster of thick tubes round a big central muzzle, military, heavy. No new download needed; sprite credits are in DRLA's credits file (not read).
6. **DRLA MIRV Launcher** (`.../sprites/weapons/unique/mirvlauncher/MIRVA0.png`). Green armoured mount with two big side housings; PDA text says it looks ripped off a mech or vehicle. Vehicle-mount look but clean, not improvised.
7. **Insane Plasma Array** (Captain Toenail; Doom Style). Preview `.../InsanePlasmaArray.png`. Four plasma guns welded together (green and magenta, two fat barrels visible): literally welded, but sci-fi coloured.
8. **Mancubus Arm** (Xim). Preview `.../MancubusArm.png`. Big bore flesh-and-metal arm cannon: monstrous, not scrap.
9. Others looked but weaker: Spray Cannon (Gothic), Heavy Chaingun (Z86), Hellstorm Cannon (Ghastly_dragon, small round muzzle), Toaster (black cone), Gas Blower (green tubes), Butcher Gun (Morpheus), DRLA Hurricane Cannon (UAC twin blue housings), DRLA Triad Cannon, BFG 2704 / Plasma Splitter (clean chrome machinery), Pyro Cannon.

Practical suggestion: because nothing matches, the cheapest route is to retint or edit one of 1 to 5 (for example Black Hole Generator
or Seeker Bazooka as the base, add a welded drum and bolted plates), and the look can be done as a short sprite edit job. Custom art would go in `art/`.
