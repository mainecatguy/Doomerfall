// Doomerfall's common and uncommon rifles (rifles 02, owner 2026-12-04, gamedesign/decisions/
// 20261204-common-rifles-and-credits-owner.md). Realm667 weapons brought in as DRLA-style guns: a magazine
// (<weapon>Clip, so a hotkey swap or a drop carries it, DoomerfallGuns.zs) loaded from bullets (Clip), semi-automatic
// (one shot per trigger pull), a reload, and the Rifles tag (DoomerfallRifleTag.zs). Always in the game, with or
// without DRLA. Authors are credited in credits.txt; the art and sounds are theirs, renamed DFBA/DFBF/DFBP (Springfield),
// DFIR/DFIP (Infantry Rifle), DFLA/DFLF/DFLP (Yellowboy) and DFHR (Hunting Rifle) so no other mod's names clash.
//
// Balance (owner): the three common rifles have DRLA's Battle Rifle's average DPS with reloads counted (200 damage per
// 120 tics: 20 shots of 5 x 1d3 every 4 tics plus a 40-tic reload, 1.667 per tic); the Bolt-Action hits hardest at the
// lowest rate, the Lever-Action is between it and the Infantry Rifle. The uncommon Hunting Rifle deals 50% more
// (2.5 per tic). Damage is Doom's hitscan roll, damage x 1d3, as DRLA's guns. The math is in work/notes/20261206-024703.md.
// Each gun's original Realm667 timing was kept where it fit and changed where the numbers needed it (noted per gun).
class DoomerfallMagRifle : Weapon abstract
{
	int magazineSize;
	property MagazineSize: magazineSize;
	bool zoomed;

	Default
	{
		Decal "BulletChip";
		Weapon.SlotNumber 4;
		Weapon.AmmoUse1 1;
		Weapon.AmmoGive1 0;
		Weapon.AmmoType2 "Clip";
		Weapon.AmmoGive2 0;
		Weapon.Kickback 100;
		+WEAPON.AMMO_OPTIONAL
		+WEAPON.NOALERT
		+WEAPON.NOAUTOFIRE
	}

	// As DRLA's guns: the first one gives only the gun, another one gives a magazine's worth of bullets.
	override bool HandlePickup(Inventory item)
	{
		if (item.GetClass() != GetClass()) return Super.HandlePickup(item);
		if (AmmoType2 && Owner.CountInv(AmmoType2) < GetDefaultByType(AmmoType2).MaxAmount)
		{
			Owner.GiveInventory(AmmoType2, magazineSize);
			item.bPickupGood = true;
		}
		return true;
	}

	// Nudges the view up (positive) or down, as DRLA's recoil actors do.
	action void Kick(double up)
	{
		A_SetPitch(pitch - up, SPF_INTERPOLATE);
	}

	// True when a reload would load nothing: the magazine is full or no bullets are left.
	action bool CannotLoad()
	{
		return CountInv(invoker.AmmoType1) >= invoker.magazineSize || CountInv(invoker.AmmoType2) < 1;
	}

	// Moves bullets from the reserve into the magazine, up to max (default: a full magazine).
	action void LoadMagazine(int max = 0)
	{
		int want = invoker.magazineSize - CountInv(invoker.AmmoType1);
		if (max > 0) want = min(want, max);
		int take = min(want, CountInv(invoker.AmmoType2));
		if (take <= 0) return;
		TakeInventory(invoker.AmmoType2, take);
		GiveInventory(invoker.AmmoType1, take);
	}

	action void SetZoom(bool on, double factor = 1.0)
	{
		invoker.zoomed = on;
		A_ZoomFactor(on ? factor : 1.0);
	}
}

// Each rifle's magazine (<weapon>Clip) derives from Ammo itself, not from a shared base: GZDoom treats a subclass of
// an Ammo subclass as that parent's ammo, so magazines with one base would merge. Not a Clip: Doomerfall tells a gun's
// magazine from its reserve by that (dd_items.cpp).

// Bolt-Action Rifle: Realm667 #1356 "Springfield Rifle" (code lolo_is_cool; sprites lolo_is_cool, Blood, Jaclyn Nash;
// sounds Wild Weasel, EA Games). The starting gun of a Rifles character (DoomerfallStartingGun.cs).
// Kept: its 37-tic shot (fire 4, hold 7, bolt cycle 26), perfect first-shot aim, sounds and quick raise.
// Changed: 38 x 1d3 per shot (was 120 x 1d3), a 5-round magazine and a 43-tic reload built from the bolt frames (the
// original fed straight from its own RifleShell ammo and had no reload).
class DoomerfallBoltActionRifle : DoomerfallMagRifle
{
	Default
	{
		DoomerfallMagRifle.MagazineSize 5;
		Tag "Bolt-Action Rifle";
		Obituary "%o got %p head blown off by %k's bolt-action rifle.";
		Inventory.PickupMessage "Picked up a Bolt-Action Rifle.";
		Inventory.PickupSound "misc/w_pkup";
		Inventory.Icon "DFBPA0";
		Weapon.SelectionOrder 24;
		Weapon.AmmoType1 "DoomerfallBoltActionRifleClip";
	}

	States
	{
	Spawn:
		DFBP A -1;
		Stop;
	Ready:
		DFBA A 1 A_WeaponReady(WRF_ALLOWRELOAD | WRF_ALLOWZOOM);
		Loop;
	Deselect:
		DFBA A 1 A_Lower(18);
		Loop;
	Select:
		DFBA A 0 A_StartSound("doomerfall/boltaction/raise", CHAN_WEAPON);
	SelectLoop:
		DFBA A 1 A_Raise(18);
		Loop;
	Fire:
		TNT1 A 0 A_JumpIfNoAmmo("Reload");
		TNT1 A 0 A_AlertMonsters;
		DFBF A 0 A_GunFlash;
		DFBF A 1 Bright { A_FireBullets(0, 0, 1, 38, "BulletPuff"); A_StartSound("doomerfall/boltaction/fire", CHAN_WEAPON); Kick(1.2); }
		DFBF BCD 1 Bright Kick(-0.2);
		DFBA D 7 Kick(-0.2);
		DFBA D 0 A_StartSound("doomerfall/boltaction/bolt", CHAN_AUTO);
		DFBA EFGHIJKLMNOPQPONMLKJIHGFED 1;
		Goto Ready;
	Reload:
		TNT1 A 0 A_JumpIf(CannotLoad(), "Ready");
		DFBA D 0 A_StartSound("doomerfall/boltaction/bolt", CHAN_AUTO);
		DFBA DEFGHIJKLMNOP 1;
		DFBA Q 16 { LoadMagazine(); A_StartSound("doomerfall/boltaction/raise", CHAN_ITEM); }
		DFBA PONMLKJIHGFED 1;
		DFBA A 1;
		Goto Ready;
	Flash:
		TNT1 A 2 A_Light2;
		TNT1 A 2 A_Light1;
		Goto LightDone;
	}
}
class DoomerfallBoltActionRifleClip : Ammo { Default { +INVENTORY.IGNORESKILL Inventory.MaxAmount 5; Inventory.Icon ""; } }

// Infantry Rifle: Realm667 #1328 "Infantry Rifle" (code Joblez; sprites Tripwire, Joblez, Cardboard Marty, Fahran,
// id Software; sounds Joblez, Cauldron, Infinity Ward). An 8-round en-bloc rifle whose bolt locks open on the last
// shot and reloads by itself.
// Kept: the 8-round clip, the last-shot sound and locked bolt, the reload frames and sounds, perfect first-shot aim.
// Changed: semi-automatic, 12 x 1d3 per shot (was 25 x 1d3), a 12-tic shot (was 20 with A_ReFire) and a 21-tic reload
// (was 24), and its .30-06 ammo is bullets.
class DoomerfallInfantryRifle : DoomerfallMagRifle
{
	Default
	{
		DoomerfallMagRifle.MagazineSize 8;
		Tag "Infantry Rifle";
		Obituary "%o was blasted to bits by %k's infantry rifle.";
		Inventory.PickupMessage "Picked up an Infantry Rifle.";
		Inventory.PickupSound "misc/w_pkup";
		Inventory.Icon "DFIPA0";
		Weapon.SelectionOrder 23;
		Weapon.AmmoType1 "DoomerfallInfantryRifleClip";
	}

	States
	{
	Spawn:
		DFIP A -1;
		Stop;
	Ready:
		DFIR A 1 A_WeaponReady(WRF_ALLOWRELOAD | WRF_ALLOWZOOM);
		Loop;
	Deselect:
		DFIR A 1 A_Lower;
		Loop;
	Select:
		DFIR A 1 A_Raise;
		Loop;
	Fire:
		TNT1 A 0 A_JumpIfNoAmmo("Reload");
		TNT1 A 0 A_AlertMonsters;
		TNT1 A 0 A_JumpIf(CountInv(invoker.AmmoType1) == 1, "FinalShot");
		DFIR B 1 Bright Offset(0, 38) { A_FireBullets(2, 2, 1, 12, "BulletPuff"); A_StartSound("doomerfall/infantry/fire", CHAN_WEAPON); Kick(0.6); }
		DFIR C 1 Offset(0, 40) Kick(-0.2);
		DFIR C 2 Offset(0, 38) Kick(-0.2);
		DFIR A 2 Offset(0, 36) Kick(-0.2);
		DFIR A 2 Offset(0, 34);
		DFIR A 2 Offset(0, 32);
		DFIR A 2;
		Goto Ready;
	FinalShot:
		DFIR B 1 Bright Offset(0, 38) { A_FireBullets(2, 2, 1, 12, "BulletPuff"); A_StartSound("doomerfall/infantry/lastshot", CHAN_WEAPON); Kick(0.6); }
		DFIR C 1 Offset(0, 40) Kick(-0.2);
		DFIR C 2 Offset(0, 38) Kick(-0.2);
		DFIR C 2 Offset(0, 36) Kick(-0.2);
		DFIR C 2 Offset(0, 34);
		DFIR C 2 Offset(0, 32);
		Goto Reload;
	Reload:
		TNT1 A 0 A_JumpIf(CannotLoad(), "Ready");
		DFIR C 2;
		DFIR D 2;
		DFIR E 2 Offset(0, 32);
		DFIR F 2 Offset(0, 34);
		TNT1 A 0 { LoadMagazine(); A_StartSound("doomerfall/infantry/load", CHAN_AUTO); }
		DFIR G 2 Offset(0, 40);
		DFIR G 1 Offset(0, 39);
		TNT1 A 0 A_StartSound("doomerfall/infantry/boltrel", CHAN_AUTO);
		DFIR H 2 Offset(0, 36);
		DFIR I 2 Offset(0, 34);
		DFIR A 2 Offset(0, 32);
		DFIR A 4;
		Goto Ready;
	}
}
class DoomerfallInfantryRifleClip : Ammo { Default { +INVENTORY.IGNORESKILL Inventory.MaxAmount 8; Inventory.Icon ""; } }

// Lever-Action Rifle: Realm667 #765 "Winchester Yellowboy" (submitted by Batandy; sprites from id Software's shotguns,
// edited, pickup by That_One_Doom_Mod; firing sound from Ubisoft's Call of Juarez: Bound in Blood, lever sound from
// FindSounds.com).
// Kept: the fire, flash and lever frames and sounds.
// Changed: one bullet of 24 x 1d3 per shot (was four of 12 x 1d3 from shotgun shells), a 22-tic shot (was 47 with
// A_ReFire), and a 10-round tube loaded one round at a time (6 tics each, 8 tics to start and finish; the original
// fed from its shells and had no reload).
class DoomerfallLeverActionRifle : DoomerfallMagRifle
{
	Default
	{
		DoomerfallMagRifle.MagazineSize 10;
		Tag "Lever-Action Rifle";
		Obituary "%o chewed on %k's lever-action rifle.";
		Inventory.PickupMessage "Picked up a Lever-Action Rifle.";
		Inventory.PickupSound "misc/w_pkup";
		Inventory.Icon "DFLPA0";
		Weapon.SelectionOrder 22;
		Weapon.AmmoType1 "DoomerfallLeverActionRifleClip";
	}

	States
	{
	Spawn:
		DFLP A -1;
		Stop;
	Ready:
		DFLA A 1 A_WeaponReady(WRF_ALLOWRELOAD | WRF_ALLOWZOOM);
		Loop;
	Deselect:
		DFLA A 1 A_Lower;
		Loop;
	Select:
		DFLA A 1 A_Raise;
		Loop;
	Fire:
		TNT1 A 0 A_JumpIfNoAmmo("Reload");
		TNT1 A 0 A_AlertMonsters;
		DFLA B 3 { A_GunFlash(); A_FireBullets(4, 4, 1, 24, "BulletPuff"); A_StartSound("doomerfall/leveraction/fire", CHAN_WEAPON); Kick(0.9); }
		DFLA CDEFGH 1 Kick(-0.15);
		TNT1 A 0 A_StartSound("doomerfall/leveraction/lever", CHAN_AUTO);
		DFLA IJKJI 2;
		DFLA GEC 1;
		Goto Ready;
	Reload:
		TNT1 A 0 A_JumpIf(CannotLoad(), "Ready");
		DFLA A 2 Offset(0, 38);
		DFLA A 2 Offset(0, 44);
	ReloadRound:
		DFLA A 3 Offset(0, 46);
		DFLA A 3 Offset(0, 44) { LoadMagazine(1); A_StartSound("doomerfall/leveraction/insert", CHAN_ITEM); }
		TNT1 A 0 A_JumpIf(!CannotLoad(), "ReloadRound");
		TNT1 A 0 A_StartSound("doomerfall/leveraction/lever", CHAN_AUTO);
		DFLA A 2 Offset(0, 38);
		DFLA A 2 Offset(0, 32);
		Goto Ready;
	Flash:
		DFLF A 3 Bright A_Light1;
		DFLF B 4 Bright A_Light2;
		Goto LightDone;
	}
}
class DoomerfallLeverActionRifleClip : Ammo { Default { +INVENTORY.IGNORESKILL Inventory.MaxAmount 10; Inventory.Icon ""; } }

// Hunting Rifle (uncommon): Realm667 #719 "Hunting Rifle". Its download carries no credits file; see credits.txt.
// Kept: its 14-tic shot frames, spread (0.5, tighter when scoped), quake, pitch kick, sounds and the scope (alt fire or
// zoom: 4x with its scope picture; the original's 12x and 24x steps and its swap to a second weapon are left out).
// Changed: semi-automatic, 22 x 1d3 per shot (was 25 x 1d3), the scoped shot takes 14 tics (was 15), and a 10-round
// magazine with a 36-tic reload (the original fed straight from bullets and had no reload).
class DoomerfallHuntingRifle : DoomerfallMagRifle
{
	Default
	{
		DoomerfallMagRifle.MagazineSize 10;
		Tag "Hunting Rifle";
		Obituary "%o was prey for %k's hunting rifle.";
		Inventory.PickupMessage "Picked up a Hunting Rifle.";
		Inventory.PickupSound "misc/w_pkup";
		Inventory.Icon "DFHRP0";
		Weapon.SelectionOrder 21;
		Weapon.AmmoType1 "DoomerfallHuntingRifleClip";
	}

	States
	{
	Spawn:
		DFHR P -1;
		Stop;
	Ready:
		TNT1 A 0 A_JumpIf(invoker.zoomed, "ReadyScoped");
		DFHR A 1 A_WeaponReady(WRF_ALLOWRELOAD | WRF_ALLOWZOOM);
		Loop;
	ReadyScoped:
		DFHR T 1 A_WeaponReady(WRF_ALLOWRELOAD | WRF_ALLOWZOOM);
		Goto Ready;
	Deselect:
		TNT1 A 0 SetZoom(false);
	DeselectLoop:
		DFHR A 1 A_Lower;
		Loop;
	Select:
		DFHR A 1 A_Raise;
		Loop;
	Fire:
		TNT1 A 0 A_JumpIfNoAmmo("Reload");
		TNT1 A 0 A_AlertMonsters;
		TNT1 A 0 A_JumpIf(invoker.zoomed, "FireScoped");
		DFHR A 0 { A_FireBullets(0.5, 0.5, -1, 22, "BulletPuff"); A_StartSound("doomerfall/hunting/fire", CHAN_WEAPON); A_Quake(2, 2, 0, 1); Kick(0.5); }
		DFHR BC 1;
		DFHR D 2;
		DFHR E 4;
		DFHR FGH 2;
		Goto Ready;
	FireScoped:
		DFHR T 0 { A_FireBullets(0.1, 0.1, -1, 22, "BulletPuff"); A_StartSound("doomerfall/hunting/fire", CHAN_WEAPON); A_Quake(2, 2, 0, 1); Kick(0.5); }
		DFHR T 14;
		Goto Ready;
	AltFire:
	Zoom:
		TNT1 A 0 { SetZoom(!invoker.zoomed, 4.0); A_StartSound("doomerfall/hunting/scope", CHAN_ITEM); }
		TNT1 A 0 A_JumpIf(invoker.zoomed, "ZoomHold");
		DFHR A 8;
		Goto Ready;
	ZoomHold:
		DFHR T 8;
		Goto Ready;
	Reload:
		TNT1 A 0 A_JumpIf(CannotLoad(), "Ready");
		TNT1 A 0 SetZoom(false);
		DFHR A 2 Offset(0, 40) A_StartSound("doomerfall/boltaction/bolt", CHAN_ITEM);
		DFHR A 2 Offset(0, 50);
		DFHR A 2 Offset(0, 60);
		DFHR A 18 Offset(0, 70);
		DFHR A 2 Offset(0, 60) { LoadMagazine(); A_StartSound("doomerfall/boltaction/raise", CHAN_ITEM); }
		DFHR A 2 Offset(0, 50);
		DFHR A 2 Offset(0, 40);
		DFHR A 6 Offset(0, 32);
		Goto Ready;
	}
}
class DoomerfallHuntingRifleClip : Ammo { Default { +INVENTORY.IGNORESKILL Inventory.MaxAmount 10; Inventory.Icon ""; } }
