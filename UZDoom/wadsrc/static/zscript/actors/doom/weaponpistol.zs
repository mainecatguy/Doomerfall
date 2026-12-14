/*
** weaponpistol.zs
**
**
**
**---------------------------------------------------------------------------
**
** Copyright 1993-1996 id Software
** Copyright 1999-2016 Marisa Heit
** Copyright 2006-2016 Christoph Oelckers
** Copyright 2017-2025 GZDoom Maintainers and Contributors
** Copyright 2025-2026 UZDoom Maintainers and Contributors
**
** SPDX-License-Identifier: GPL-3.0-or-later
**
**---------------------------------------------------------------------------
**
*/

// --------------------------------------------------------------------------
//
// Pistol
//
// --------------------------------------------------------------------------

class Pistol : DoomWeapon
{
	Default
	{
		Weapon.SelectionOrder 1900;
		Weapon.AmmoUse 1;
		Weapon.AmmoGive 20;
		Weapon.AmmoType "Clip";
		Obituary "$OB_MPPISTOL";
		+WEAPON.WIMPY_WEAPON
		Inventory.Pickupmessage "$PICKUP_PISTOL_DROPPED";
		Tag "$TAG_PISTOL";
	}
	States
	{
	Ready:
		PISG A 1 A_WeaponReady;
		Loop;
	Deselect:
		PISG A 1 A_Lower;
		Loop;
	Select:
		PISG A 1 A_Raise;
		Loop;
	Fire:
		PISG A 4;
		PISG B 6 A_FirePistol;
		PISG C 4;
		PISG B 5 A_ReFire;
		Goto Ready;
	Flash:
		PISF A 7 Bright A_Light1;
		Goto LightDone;
		PISF A 7 Bright A_Light1;
		Goto LightDone;
 	Spawn:
		PIST A -1;
		Stop;
	}
}

//===========================================================================
//
// Code (must be attached to StateProvider)
//
//===========================================================================

extend class StateProvider
{
	//===========================================================================
	// This is also used by the shotgun and chaingun
	//===========================================================================

	protected action void GunShot(bool accurate, Class<Actor> pufftype, double pitch)
	{
		DD_GunShots(accurate, 1, pufftype, pitch); // Doomerfall
	}

	// Doomerfall: the bullets of one shot of Doom's own guns, after the Shotguns skill and the loaded ammo (DD_Shot, as in
	// A_FireBullets). A shot no item changed is Doom's own: the same random numbers in the same order, none for an
	// accurate bullet's aim or for height while vertspread is off. sg2 is the Super Shotgun's spread and random numbers.
	protected action void DD_GunShots(bool accurate, int bullets, class<Actor> pufftype, double pitch, bool sg2 = false)
	{
		double spreadXY = sg2 ? 11.25 : 5.625;
		double spreadZ = sg2 ? 7.097 : (GetCVar ("vertspread") && !sv_novertspread) ? 3.549 : 0.;
		let shot = new("DDShot");
		shot.SetAim(self, angle, pitch, PLAYERMISSILERANGE, pufftype, 0, true, stateinfo != null ? stateinfo.mPSPIndex : 0);
		DD_Shot(player, accurate ? DDShot.Accurate : DDShot.Spread, bullets, 5, spreadXY, spreadZ, null, shot);

		for (int i = 0; i < shot.pellets + max(0, shot.extra); i++)
		{
			int damage = shot.RolledDamage(sg2 ? random[FireSG2](1, 3) : random[GunShot](1, 3));
			bool extra = i >= shot.pellets;
			double xy = extra ? shot.extraSpreadXY : shot.spreadXY;
			double z = extra ? shot.extraSpreadZ : shot.spreadZ;
			double ang = angle, slope = pitch;
			if (xy != 0) ang += (sg2 ? Random2[FireSG2]() : Random2[GunShot]()) * (xy / 256);
			if (z != 0) slope += (sg2 ? Random2[FireSG2]() : Random2[GunShot]()) * (z / 256);
			LineAttack(ang, PLAYERMISSILERANGE, slope, damage, 'Hitscan', pufftype);
		}
	}

	//===========================================================================
	action void A_FirePistol()
	{
		bool accurate;

		if (player != null)
		{
			Weapon weap = player.ReadyWeapon;
			if (weap != null && invoker == weap && stateinfo != null && stateinfo.mStateType == STATE_Psprite)
			{
				if (!weap.DepleteAmmo (weap.bAltFire, true))
					return;

				player.SetPsprite(PSP_FLASH, weap.FindState('Flash'), true);
			}
			player.mo.PlayAttacking2 ();

			accurate = !player.refire;
		}
		else
		{
			accurate = true;
		}

		A_StartSound ("weapons/pistol", CHAN_WEAPON);
		GunShot (accurate, "BulletPuff", BulletSlope ());
	}
}
