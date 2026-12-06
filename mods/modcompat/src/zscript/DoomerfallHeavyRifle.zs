// The Heavy Rifle (rifles 02, owner 2026-12-04): Schism's "anti-material Heavy Assault Rifle" (Schism 0.97D,
// Actors/Weapons/Slot 4/HeavyRifle.txt, Schism_HeavyRifle) as a rare Doomerfall rifle. Extremely powerful by the
// owner's wish; its damage is Schism's, not toned down. It exists only when Schism is loaded: this file is in
// modcompat.pk3, its sprites (HRIF, HRIA, HRIS, HRII, HAR1) and sounds (Rifle/Fire, Rifle/Open, Rifle/Close, SRBOLT,
// Reload) come from the loaded Schism, and DoomerfallHeavyRifleDrops below never places one without Schism's own
// Heavy Rifle class.
//
// Untangled from Schism: no Schism base class, player-class sprite variants (Paladin, Sorcerer), kick, taunt,
// grenade, quick spell, enchanting, fatality or salute states, no Schism inventory tokens (Zoomed, JustFired,
// Reloading...) and no ACS. Its ammo is our bullets (Clip) instead of Schism's Clip3; the magazine is
// DoomerfallHeavyRifleClip (10 + 1 in the chamber, as Schism: a reload with a round left loads 11).
//
// Kept from Schism: per shot a point-blank hit of 40 (no roll, 150 units) and a round of random(50, 80) x 1d3 whose
// puff bursts into Schism's HeavyRifleHitFlame; the fire, recoil, bolt and reload frames and timings (fire again
// from the 4th tic of a shot, a 50-tic reload); the aim-down-sights zoom (alt fire, 1.3x), whose shots are exact and
// unrolled. Added: the rounds are incendiary (owner: "probably incendiary rounds"): a hit monster also burns for 20
// damage over 3 seconds (DoomerfallBurn).
class DoomerfallHeavyRifle : DoomerfallMagRifle
{
	const BurnPerHit = 20;

	Default
	{
		DoomerfallMagRifle.MagazineSize 10;
		Tag "Heavy Rifle";
		Obituary "%o was shot through with %k's heavy rifle.";
		Inventory.PickupMessage "Picked up the Heavy Rifle.";
		Inventory.PickupSound "SRBOLT";
		Inventory.Icon "HAR1A0";
		Weapon.SelectionOrder 20;
		Weapon.AmmoType1 "DoomerfallHeavyRifleClip";
		Scale 0.9;
		+WEAPON.NOAUTOAIM
	}

	// Schism loads 10, or 11 when a round is still chambered.
	action void LoadHeavy()
	{
		int full = CountInv(invoker.AmmoType1) > 0 ? 11 : 10;
		int take = min(full - CountInv(invoker.AmmoType1), CountInv(invoker.AmmoType2));
		if (take <= 0) return;
		TakeInventory(invoker.AmmoType2, take);
		GiveInventory(invoker.AmmoType1, take);
	}

	action void HeavyShot(bool scoped)
	{
		A_AlertMonsters();
		A_FireBullets(0, 0, 1, 40, "DoomerfallHeavyRiflePointBlank", FBF_NORANDOM | FBF_NOFLASH, 150);
		A_StartSound("Rifle/Fire", CHAN_WEAPON);
		if (scoped) A_FireBullets(0, 0, 1, random(50, 80), "DoomerfallHeavyRiflePuff", FBF_NORANDOM | FBF_USEAMMO);
		else A_FireBullets(2, 2, 1, random(50, 80), "DoomerfallHeavyRiflePuff", FBF_USEAMMO);
		A_Recoil(1);
		A_StartSound("Rifle/Open", CHAN_WEAPON);
	}

	States
	{
	Spawn:
		HAR1 A -1;
		Stop;
	Select:
		TNT1 A 0 A_Raise;
		Wait;
	Deselect:
		TNT1 A 0 SetZoom(false);
		HRIS ABCD 2;
	DeselectLoop:
		TNT1 A 0 A_Lower;
		TNT1 A 1 A_Lower;
		Loop;
	Ready:
		TNT1 A 0 A_JumpIf(invoker.zoomed, "ReadyZoomed");
		HRIF A 1 A_WeaponReady(WRF_ALLOWRELOAD | WRF_ALLOWZOOM);
		Loop;
	ReadyZoomed:
		HRII E 1 A_WeaponReady(WRF_ALLOWRELOAD | WRF_ALLOWZOOM);
		Goto Ready;
	Fire:
		TNT1 A 0 Offset(0, 32);
		TNT1 A 0 A_JumpIfNoAmmo("Reload");
		TNT1 A 0 A_JumpIf(invoker.zoomed, "FireZoomed");
		HRIA A 2 Bright HeavyShot(false);
		TNT1 A 0 A_SetPitch(pitch - 5.0);
		HRIA CD 1 A_SetPitch(pitch + 1);
		HRIA D 1 Offset(0, 30) A_WeaponReady;
		HRIA D 1 { A_SetPitch(pitch + 1); A_WeaponReady(); }
		HRIA D 1 Offset(0, 32) { A_SetPitch(pitch + 1); A_WeaponReady(); }
		HRIA D 1 { A_SetPitch(pitch + 1); A_WeaponReady(); }
		TNT1 A 0 { A_SetPitch(pitch + 1); A_StartSound("Rifle/Close", CHAN_WEAPON); }
		HRIA CB 1 A_WeaponReady;
		Goto Ready;
	FireZoomed:
		HRII F 2 Bright HeavyShot(true);
		TNT1 A 0 A_SetPitch(pitch + 2.6);
		HRII H 2 A_SetPitch(pitch - 4.0);
		HRII H 2 Offset(0, 35) A_WeaponReady;
		HRII H 1 Offset(0, 33) { A_SetPitch(pitch + 1.0); A_WeaponReady(); }
		HRII G 1 Offset(0, 32) A_WeaponReady;
		TNT1 A 0 A_StartSound("Rifle/Close", CHAN_WEAPON);
		HRII G 1 Offset(0, 30) A_WeaponReady;
		HRII E 1 Offset(0, 35) { A_SetPitch(pitch + 0.4); A_WeaponReady(); }
		HRII E 1 Offset(0, 33) A_WeaponReady;
		HRII E 1 Offset(0, 32) A_WeaponReady;
		Goto Ready;
	AltFire:
	Zoom:
		TNT1 A 0 A_JumpIf(invoker.zoomed, "ZoomOut");
		TNT1 A 0 SetZoom(true, 1.3);
		HRII ABCD 1;
		HRII E 4;
		Goto Ready;
	ZoomOut:
		TNT1 A 0 SetZoom(false);
		HRII EDCBA 1;
		Goto Ready;
	Reload:
		TNT1 A 0 A_JumpIf(CountInv(invoker.AmmoType1) >= 11 || CountInv(invoker.AmmoType2) < 1, "Ready");
		TNT1 A 0 SetZoom(false);
		TNT1 A 0 A_StartSound("Reload", CHAN_ITEM);
		HRIF B 1;
		HRIF B 1 Offset(-4, 29);
		HRIF CD 1 Offset(0, 32);
		HRIF EF 1;
		HRIF F 1 Offset(3, 36);
		HRIF G 1 Offset(0, 32);
		HRIF G 1 Offset(3, 34);
		HRIF G 1 Offset(6, 38);
		HRIF G 2 Offset(8, 39);
		HRIF G 5 Offset(9, 40);
		HRIF G 2 Offset(9, 39);
		HRIF H 1 Offset(8, 37);
		HRIF H 1 Offset(5, 33);
		HRIF I 1 Offset(2, 32);
		HRIF I 2 Offset(0, 32);
		HRIF I 1 Offset(4, 30);
		HRIF I 1 Offset(6, 29);
		HRIF I 1 Offset(9, 28);
		HRIF I 1 Offset(10, 28);
		HRIF H 1 Offset(9, 27);
		HRIF H 1 Offset(6, 28);
		HRIF H 1 Offset(4, 31);
		HRIF G 3 Offset(0, 32);
		HRIF F 1;
		HRIF F 1 Offset(-2, 34);
		HRIF E 1;
		TNT1 A 0 { LoadHeavy(); A_StartSound("SRBOLT", CHAN_ITEM); }
		HRIF E 1 Offset(-2, 34);
		HRIF E 1 Offset(0, 36);
		HRIF E 1 Offset(2, 38);
		HRIF E 1 Offset(4, 40);
		HRIF E 2 Offset(5, 41);
		HRIF E 1 Offset(4, 39);
		HRIF E 1 Offset(2, 36);
		HRIF E 1 Offset(0, 34);
		HRIF E 1;
		HRIF DCB 1 Offset(0, 32);
		Goto Ready;
	}
}
class DoomerfallHeavyRifleClip : Ammo { Default { +INVENTORY.IGNORESKILL Inventory.MaxAmount 11; Inventory.Icon ""; } }

// Schism's point-blank puff (shotpuff) without its effects.
class DoomerfallHeavyRiflePointBlank : BulletPuff
{
	Default
	{
		+NOEXTREMEDEATH
		+BLOODLESSIMPACT
		RenderStyle "None";
	}
}

// The round's puff: Schism's HeavyRifleHitFlame burst where it lands, and the monster it hit burns.
class DoomerfallHeavyRiflePuff : BulletPuff
{
	Default
	{
		+HITTRACER
		+PUFFGETSOWNER
		+PUFFONACTORS
		DamageType "Fire";
	}

	override void PostBeginPlay()
	{
		Super.PostBeginPlay();
		String flame = "HeavyRifleHitFlame"; // Schism's; looked up at run time so this file builds without Schism.
		class<Actor> fc = flame;
		if (fc)
		{
			let f = Spawn(fc, pos, ALLOW_REPLACE);
			if (f) { f.target = target; f.angle = frandom(0, 360); }
		}
		if (tracer && tracer.bIsMonster && tracer.health > 0)
			DoomerfallBurn.Apply(tracer, DoomerfallHeavyRifle.BurnPerHit, target);
	}
}

// Where Heavy Rifles come from (rare, owner): with Schism loaded, a third of the Marksman Rifles (DRLA's rare-tier
// rifle, WeaponValues.txt) that appear in a map become Heavy Rifles. The coin is the item's fixed loot seed when the
// engine gave it one (a Daggerfall map: the same item every visit, no random number drawn), else Doom's random numbers.
// The swap is made in the next tic: the Heavy Rifle takes the Marksman Rifle's place, toss and loot identity.
// Does nothing without Schism (its Schism_HeavyRifle class) or without DRLA.
class DoomerfallHeavyRifleDrops : EventHandler
{
	Array<Actor> swaps;
	bool active;

	override void OnRegister()
	{
		class<Actor> schism = "Schism_HeavyRifle";
		active = schism != null;
	}

	static bool Heads(Actor pickup)
	{
		int seed = pickup.DD_LootSeed();
		if (seed == 0) return random[DoomerfallHeavyRifle](0, 2) == 0;
		uint h = uint(seed) * 2246822519u;
		return ((h >> 15) % 3) == 0;
	}

	override void WorldThingSpawned(WorldEvent e)
	{
		if (!active || !e.Thing || e.Thing.GetClassName() != 'RLMarksmanRiflePickup') return;
		if (Inventory(e.Thing) && Inventory(e.Thing).Owner) return;
		if (Heads(e.Thing)) swaps.Push(e.Thing);
	}

	override void WorldTick()
	{
		if (swaps.Size() == 0) return;
		for (int i = 0; i < swaps.Size(); i++)
		{
			let rifle = swaps[i];
			if (!rifle || (Inventory(rifle) && Inventory(rifle).Owner)) continue;
			let heavy = Actor.Spawn("DoomerfallHeavyRifle", rifle.pos, NO_REPLACE);
			if (heavy)
			{
				heavy.angle = rifle.angle;
				heavy.vel = rifle.vel;
				heavy.bDropped = rifle.bDropped;
				Inventory(heavy).bTossed = Inventory(rifle) && Inventory(rifle).bTossed;
				heavy.DD_TakeLootId(rifle); // Daggerfall rolls the gun's material from it (dd_items.cpp).
			}
			rifle.Destroy();
		}
		swaps.Clear();
	}
}
