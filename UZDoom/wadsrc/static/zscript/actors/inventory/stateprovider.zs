/*
** stateprovider.zs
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

class StateProvider : Inventory
{
	//==========================================================================
	//
	// State jump function
	//
	//==========================================================================

	action state A_JumpIfNoAmmo(statelabel label)
	{
		if (stateinfo == null || stateinfo.mStateType != STATE_Psprite || player == null || player.ReadyWeapon == null ||
			player.ReadyWeapon.CheckAmmo(player.ReadyWeapon.bAltFire, false, true))
		{
			return null;
		}
		else return ResolveState(label);
	}

	//===========================================================================
	//
	// Modified code pointer from Skulltag
	//
	//===========================================================================

	action state A_CheckForReload(int count, statelabel jump, bool dontincrement = false)
	{
		if (stateinfo == null || stateinfo.mStateType != STATE_Psprite || player == null || player.ReadyWeapon == null)
		{
			return null;
		}

		state ret = null;

		let weapon = player.ReadyWeapon;

		int ReloadCounter = weapon.ReloadCounter;
		if (!dontincrement || ReloadCounter != 0)
			ReloadCounter = (weapon.ReloadCounter+1) % count;
		else // 0 % 1 = 1?  So how do we check if the weapon was never fired?  We should only do this when we're not incrementing the counter though.
			ReloadCounter = 1;

		// If we have not made our last shot...
		if (ReloadCounter != 0)
		{
			// Go back to the refire frames, instead of continuing on to the reload frames.
			ret = ResolveState(jump);
		}
		else
		{
			// We need to reload. However, don't reload if we're out of ammo.
			weapon.CheckAmmo(false, false);
		}
		if (!dontincrement)
		{
			weapon.ReloadCounter = ReloadCounter;
		}
		return ret;
	}

	//===========================================================================
	//
	// Resets the counter for the above function
	//
	//===========================================================================

	action void A_ResetReloadCounter()
	{
		if (stateinfo != null && stateinfo.mStateType == STATE_Psprite && player != null && player.ReadyWeapon != null)
			player.ReadyWeapon.ReloadCounter = 0;
	}

	// Doomerfall: the pellet count of a spread shot after the player's items had their say (Inventory.ModifyPellets).
	// No item changes it unless the Doomerfall mod gives one, so other games are unchanged.
	static int DD_Pellets(PlayerInfo player, int pellets)
	{
		if (!player || !player.mo) return pellets;
		for (let item = player.mo.Inv; item; item = item.Inv) pellets = item.ModifyPellets(player.ReadyWeapon, pellets);
		return pellets;
	}

	// Doomerfall: the factor on a player shot's spread after the player's items had their say (Inventory.ModifySpread),
	// 1 unless the Doomerfall mod gives such an item.
	static double DD_Spread(PlayerInfo player)
	{
		double factor = 1;
		if (!player || !player.mo) return factor;
		for (let item = player.mo.Inv; item; item = item.Inv) factor = item.ModifySpread(player.ReadyWeapon, factor);
		return factor;
	}

	// Doomerfall: one player shot as the gun asked for it, after the Shotguns skill (DD_Pellets and DD_Spread, which a
	// spread shot asks first), then after every item's Inventory.ModifyShot. Unchanged unless the Doomerfall mod gives
	// such an item.
	static DDShot DD_Shot(PlayerInfo player, int kind, int pellets, double damage, double spreadXY, double spreadZ, class<Actor> missile = null, DDShot shot = null)
	{
		if (!shot) shot = new("DDShot");
		shot.weap = player ? player.ReadyWeapon : null;
		shot.kind = kind;
		shot.missile = missile;
		shot.gunPellets = pellets;
		shot.gunDamage = damage;
		shot.gunSpreadXY = spreadXY;
		shot.gunSpreadZ = spreadZ;
		if (kind == DDShot.Spread || kind == DDShot.Explicit) pellets = DD_Pellets(player, pellets);
		double factor = kind == DDShot.Accurate ? 1. : DD_Spread(player);
		shot.pellets = pellets;
		shot.damage = damage;
		shot.spreadXY = kind == DDShot.Accurate ? 0. : spreadXY * factor; // an accurate shot has none; gunSpread is the call's
		shot.spreadZ = kind == DDShot.Accurate ? 0. : spreadZ * factor;
		if (player && player.mo) for (let item = player.mo.Inv; item; item = item.Inv) item.ModifyShot(shot);
		if (player && player.mo) for (let item = player.mo.Inv; item; item = item.Inv) item.GunFired(shot.weap, missile);
		return shot;
	}


	//---------------------------------------------------------------------------
	//
	//
	//
	//---------------------------------------------------------------------------

	action void A_FireBullets(double spread_xy, double spread_z, int numbullets, int damageperbullet, class<Actor> pufftype = "BulletPuff", int flags = 1, double range = 0, class<Actor> missile = null, double Spawnheight = 32, double Spawnofs_xy = 0)
	{
		let player = player;
		if (!player) return;

		let pawn = PlayerPawn(self);
		let weapon = player.ReadyWeapon;

		int i;
		double bangle;
		double bslope = 0.;
		int laflags = (flags & FBF_NORANDOMPUFFZ)? LAF_NORANDOMPUFFZ : 0;
		FTranslatedLineTarget t;

		if ((flags & FBF_USEAMMO) && weapon &&  stateinfo != null && stateinfo.mStateType == STATE_Psprite)
		{
			if (!weapon.DepleteAmmo(weapon.bAltFire, true))
				return;	// out of ammo
		}

		if (range == 0)	range = PLAYERMISSILERANGE;

		if (!(flags & FBF_NOFLASH)) pawn.PlayAttacking2 ();

		if (!(flags & FBF_NOPITCH)) bslope = BulletSlope();
		bangle = Angle;

		if (pufftype == NULL) pufftype = 'BulletPuff';

		if (weapon != NULL)
		{
			A_StartSound(weapon.AttackSound, CHAN_WEAPON);
		}

		// Doomerfall: the shot after the Shotguns skill and the loaded ammo (DD_Shot). An accurate shot nothing changed
		// takes Doom's own path below; anything else takes the spread loop.
		bool accurate = (numbullets == 1 && !player.refire) || numbullets == 0;
		let fire = new("DDShot"); // Doomerfall: where the shot goes, for an item that fires its bullets itself (DDShot.FireBullet)
		fire.SetAim(self, bangle, bslope, range, pufftype, laflags, !(flags & FBF_NORANDOM), stateinfo != null ? stateinfo.mPSPIndex : 0);
		let shot = DD_Shot(player, accurate ? DDShot.Accurate : (flags & FBF_EXPLICITANGLE) ? DDShot.Explicit : DDShot.Spread,
			(accurate || numbullets < 0) ? 1 : numbullets, damageperbullet, spread_xy, spread_z, missile, fire);
		if (accurate && shot.pellets == 1 && shot.spreadXY == 0 && shot.spreadZ == 0 && shot.extra <= 0)
		{
			int damage = shot.PelletDamage(!(flags & FBF_NORANDOM)); // Doomerfall

			let puff = LineAttack(bangle, range, bslope, damage, 'Hitscan', pufftype, laflags, t);

			if (missile != null)
			{
				bool temp = false;
				double ang = Angle - 90;
				Vector2 ofs = AngleToVector(ang, Spawnofs_xy);
				Actor proj = SpawnPlayerMissile(missile, bangle, ofs.X, ofs.Y, Spawnheight);
				if (proj)
				{
					if (!puff)
					{
						temp = true;
						puff = LineAttack(bangle, range, bslope, 0, 'Hitscan', pufftype, laflags | LAF_NOINTERACT, t);
					}
					AimBulletMissile(proj, puff, flags, temp, false);
					if (t.unlinked)
					{
						// Arbitary portals will make angle and pitch calculations unreliable.
						// So use the angle and pitch we passed instead.
						proj.Angle = bangle;
						proj.Pitch = bslope;
						proj.Vel3DFromAngle(proj.Speed, proj.Angle, proj.Pitch);
					}
				}
			}
		}
		else
		{
			numbullets = shot.pellets; // Doomerfall: DD_Shot above
			spread_xy = shot.spreadXY;
			spread_z = shot.spreadZ;
			for (i = 0; i < numbullets + max(0, shot.extra); i++) // Doomerfall: plus the shot's extra bullets
			{
				double pangle = bangle;
				double slope = bslope;

				if (shot.kind == DDShot.Explicit) // Doomerfall: FBF_EXPLICITANGLE
				{
					pangle += spread_xy;
					slope += spread_z;
				}
				else if (i < numbullets)
				{
					pangle += spread_xy * Random2[cabullet]() / 255.;
					slope += spread_z * Random2[cabullet]() / 255.;
				}
				if (i >= numbullets) // Doomerfall: an extra bullet (DDShot.extra)
				{
					pangle += shot.extraSpreadXY * Random2[cabullet]() / 255.;
					slope += shot.extraSpreadZ * Random2[cabullet]() / 255.;
				}

				int damage = shot.PelletDamage(!(flags & FBF_NORANDOM)); // Doomerfall

				let puff = LineAttack(pangle, range, slope, damage, 'Hitscan', pufftype, laflags, t);

				if (missile != null)
				{
					bool temp = false;
					double ang = Angle - 90;
					Vector2 ofs = AngleToVector(ang, Spawnofs_xy);
					Actor proj = SpawnPlayerMissile(missile, bangle, ofs.X, ofs.Y, Spawnheight);
					if (proj)
					{
						if (!puff)
						{
							temp = true;
							puff = LineAttack(bangle, range, bslope, 0, 'Hitscan', pufftype, laflags | LAF_NOINTERACT, t);
						}
						AimBulletMissile(proj, puff, flags, temp, false);
						if (t.unlinked)
						{
							// Arbitary portals will make angle and pitch calculations unreliable.
							// So use the angle and pitch we passed instead.
							proj.Angle = bangle;
							proj.Pitch = bslope;
							proj.Vel3DFromAngle(proj.Speed, proj.Angle, proj.Pitch);
						}
					}
				}
			}
		}
	}


	//==========================================================================
	//
	// A_FireProjectile
	//
	//==========================================================================

	action Actor, Actor A_FireProjectile(class<Actor> missiletype, double angle = 0, bool useammo = true, double spawnofs_xy = 0, double spawnheight = 0, int flags = 0, double pitch = 0)
	{
		let player = self.player;
		if (!player) return null, null;

		let weapon = player.ReadyWeapon;

		FTranslatedLineTarget t;

			// Only use ammo if called from a weapon
		if (useammo && weapon && stateinfo != null && stateinfo.mStateType == STATE_Psprite)
		{
			if (!weapon.DepleteAmmo(weapon.bAltFire, true))
				return null, null;	// out of ammo
		}

		if (missiletype)
		{
			// Doomerfall: the spread is the angle and pitch offsets (DD_Shot). A projectile's damage is its own, so only
			// the offsets are taken back.
			let shot = DD_Shot(player, DDShot.Projectile, 1, 0, angle, pitch, missiletype);
			angle = shot.spreadXY;
			pitch = shot.spreadZ;
			double ang = self.Angle - 90;
			Vector2 ofs = AngleToVector(ang, spawnofs_xy);
			double shootangle = self.Angle;

			if (flags & FPF_AIMATANGLE) shootangle += angle;

			// Temporarily adjusts the pitch
			double saved_player_pitch = self.Pitch;
			self.Pitch += pitch;

			Actor misl, realmisl;
			[misl, realmisl] = SpawnPlayerMissile (missiletype, shootangle, ofs.X, ofs.Y, spawnheight, t, false, (flags & FPF_NOAUTOAIM) != 0);
			self.Pitch = saved_player_pitch;

			if (realmisl && flags & FPF_TRANSFERTRANSLATION)
				realmisl.Translation = Translation;

			// automatic handling of seeker missiles
			if (misl)
			{
				if (t.linetarget && !t.unlinked && misl.bSeekerMissile)
					misl.tracer = t.linetarget;
				if (!(flags & FPF_AIMATANGLE))
				{
					// This original implementation is to aim straight ahead and then offset
					// the angle from the resulting direction.
					misl.Angle += angle;
					misl.VelFromAngle(misl.Vel.XY.Length());
				}
			}
			return misl, realmisl;
		}
		return null, null;
	}

//==========================================================================
//
// A_CustomPunch
//
// Berserk is not handled here. That can be done with A_CheckIfInventory
//
//==========================================================================

	action void  A_CustomPunch(int damage, bool norandom = false, int flags = CPF_USEAMMO, class<Actor> pufftype = "BulletPuff", double range = 0, double lifesteal = 0, int lifestealmax = 0, class<BasicArmorBonus> armorbonustype = "ArmorBonus", sound MeleeSound = 0, sound MissSound = "")
	{
		let player = self.player;
		if (!player) return;

		let weapon = player.ReadyWeapon;

		double angle;
		double pitch;
		FTranslatedLineTarget t;
		int			actualdamage;

		if (!norandom)
			damage *= random[cwpunch](1, 8);

		angle = self.Angle + random2[cwpunch]() * (5.625 / 256);
		if (range == 0) range = DEFMELEERANGE;
		pitch = AimLineAttack (angle, range, t, 0., ALF_CHECK3D);

		// only use ammo when actually hitting something!
		if ((flags & CPF_USEAMMO) && t.linetarget && weapon && stateinfo != null && stateinfo.mStateType == STATE_Psprite)
		{
			if (!weapon.DepleteAmmo(weapon.bAltFire, true))
				return;	// out of ammo
		}

		if (pufftype == NULL)
			pufftype = 'BulletPuff';
		int puffFlags = LAF_ISMELEEATTACK | ((flags & CPF_NORANDOMPUFFZ) ? LAF_NORANDOMPUFFZ : 0);

		Actor puff;
		[puff, actualdamage] = LineAttack (angle, range, pitch, damage, 'Melee', pufftype, puffFlags, t);

		if (!t.linetarget)
		{
			if (MissSound) A_StartSound(MissSound, CHAN_WEAPON);
		}
		else
		{
			if (lifesteal > 0 && !(t.linetarget.bDontDrain))
			{
				if (flags & CPF_STEALARMOR)
				{
					if (armorbonustype == NULL)
					{
						armorbonustype = 'ArmorBonus';
					}
					if (armorbonustype != NULL)
					{
						let armorbonus = BasicArmorBonus(Spawn(armorbonustype));
						if (armorbonus)
						{
							armorbonus.SaveAmount *= int(actualdamage * lifesteal);
							if (lifestealmax > 0) armorbonus.MaxSaveAmount = lifestealmax;
							armorbonus.bDropped = true;
							armorbonus.ClearCounters();

							if (!armorbonus.CallTryPickup(self))
							{
								armorbonus.Destroy ();
							}
						}
					}
				}
				else
				{
					GiveBody (int(actualdamage * lifesteal), lifestealmax);
				}
			}
			if (weapon != NULL)
			{
				if (MeleeSound) A_StartSound(MeleeSound, CHAN_WEAPON);
				else			A_StartSound(weapon.AttackSound, CHAN_WEAPON);
			}

			if (!(flags & CPF_NOTURN))
			{
				// turn to face target
				self.Angle = t.angleFromSource;
			}

			if (flags & CPF_PULLIN) self.bJustAttacked = true;
			if (flags & CPF_DAGGER) t.linetarget.DaggerAlert (self);
		}
	}

	//==========================================================================
	//
	// customizable railgun attack function
	//
	//==========================================================================

	action void A_RailAttack(int damage, int spawnofs_xy = 0, bool useammo = true, color color1 = 0, color color2 = 0, int flags = 0, double maxdiff = 0, class<Actor> pufftype = "BulletPuff", double spread_xy = 0, double spread_z = 0, double range = 0, int duration = 0, double sparsity = 1.0, double driftspeed = 1.0, class<Actor> spawnclass = "none", double spawnofs_z = 0, int spiraloffset = 270, int limit = 0)
	{
		if (range == 0) range = 8192;
		if (sparsity == 0) sparsity=1.0;

		let player = self.player;
		if (!player) return;

		let weapon = player.ReadyWeapon;

		if (useammo && weapon != NULL && stateinfo != null && stateinfo.mStateType == STATE_Psprite)
		{
			if (!weapon.DepleteAmmo(weapon.bAltFire, true))
				return;	// out of ammo
		}

		if (!(flags & RGF_EXPLICITANGLE))
		{
			spread_xy = spread_xy * Random2[crailgun]() / 255.;
			spread_z = spread_z * Random2[crailgun]() / 255.;
		}

		FRailParams p;
		p.damage = damage;
		p.offset_xy = spawnofs_xy;
		p.offset_z = spawnofs_z;
		p.color1 = color1;
		p.color2 = color2;
		p.maxdiff = maxdiff;
		p.flags = flags;
		p.puff = pufftype;
		p.angleoffset = spread_xy;
		p.pitchoffset = spread_z;
		p.distance = range;
		p.duration = duration;
		p.sparsity = sparsity;
		p.drift = driftspeed;
		p.spawnclass = spawnclass;
		p.SpiralOffset = SpiralOffset;
		p.limit = limit;
		for (let item = Inv; item; item = item.Inv) item.GunFired(weapon, null); // Doomerfall: the loaded ammo's shot sound
		self.RailAttack(p);
	}



	//---------------------------------------------------------------------------
	//
	// PROC A_ReFire
	//
	// The player can re-fire the weapon without lowering it entirely.
	//
	//---------------------------------------------------------------------------

	action void A_ReFire(statelabel flash = null, bool autoSwitch = true)
	{
		let player = player;
		bool pending;

		if (NULL == player)
		{
			return;
		}
		pending = player.PendingWeapon != WP_NOCHANGE && (player.WeaponState & WF_REFIRESWITCHOK);
		if ((player.cmd.buttons & BT_ATTACK)
			&& !player.ReadyWeapon.bAltFire && !pending && player.health > 0)
		{
			player.refire++;
			player.mo.FireWeapon(ResolveState(flash));
		}
		else if ((player.cmd.buttons & BT_ALTATTACK)
			&& player.ReadyWeapon.bAltFire && !pending && player.health > 0)
		{
			player.refire++;
			player.mo.FireWeaponAlt(ResolveState(flash));
		}
		else
		{
			player.refire = 0;
			player.ReadyWeapon.CheckAmmo (player.ReadyWeapon.bAltFire? Weapon.AltFire : Weapon.PrimaryFire, autoSwitch);
		}
	}



	action void A_ClearReFire()
	{
		if (NULL != player)	player.refire = 0;
	}
}

class CustomInventory : StateProvider
{
	Default
	{
		DefaultStateUsage SUF_ACTOR|SUF_OVERLAY|SUF_ITEM;
	}

	//---------------------------------------------------------------------------
	//
	//
	//---------------------------------------------------------------------------

	// This is only here, because these functions were originally exported on Inventory, despite only working for weapons, so this is here to satisfy some potential old mods having called it through CustomInventory.
	deprecated("2.3", "must be called from Weapon") action void A_GunFlash(statelabel flash = null, int flags = 0) {}
	deprecated("2.3", "must be called from Weapon") action void A_Lower() {}
	deprecated("2.3", "must be called from Weapon") action void A_Raise() {}
	deprecated("2.3", "must be called from Weapon") action void A_CheckReload() {}
	deprecated("3.7", "must be called from Weapon") action void A_WeaponReady(int flags = 0) {}	// this was somehow missed in 2.3 ...
	native bool CallStateChain (Actor actor, State state);

	//===========================================================================
	//
	// ACustomInventory :: SpecialDropAction
	//
	//===========================================================================

	override bool SpecialDropAction (Actor dropper)
	{
		return CallStateChain (dropper, FindState('Drop'));
	}

	//===========================================================================
	//
	// ACustomInventory :: Use
	//
	//===========================================================================

	override bool Use (bool pickup)
	{
		return CallStateChain (Owner, FindState('Use'));
	}

	//===========================================================================
	//
	// ACustomInventory :: TryPickup
	//
	//===========================================================================

	override bool TryPickup (in out Actor toucher)
	{
		let pickupstate = FindState('Pickup');
		bool useok = CallStateChain (toucher, pickupstate);
		if ((useok || pickupstate == NULL) && FindState('Use') != NULL)
		{
			useok = Super.TryPickup (toucher);
		}
		else if (useok)
		{
			GoAwayAndDie();
		}
		return useok;
	}
}

// Doomerfall: one shot of the player's held gun, made by StateProvider.DD_Shot for A_FireBullets, A_FireProjectile
// and Doom's own pistol, chaingun and shotguns (DD_GunShots, weaponpistol.zs), whose shots are Accurate or Spread.
// The gun* fields are what the gun asked for; the others start as that after the Shotguns skill (its extra pellets and
// narrower spread) and are what fires once every item's Inventory.ModifyShot has changed them. Spreads are degrees:
// the half-width of a random spread (Spread), or a fixed offset from the aim (Explicit, and a projectile's angle and
// pitch offsets). An Accurate shot (a hitscan gun's first single bullet) starts with no spread; its gunSpread is the
// call's, which the gun's later shots use.
class DDShot play
{
	enum EKind
	{
		Accurate,   // A_FireBullets, one bullet straight at the aim
		Spread,     // A_FireBullets, each bullet at a random offset within the spread
		Explicit,   // A_FireBullets with FBF_EXPLICITANGLE: every bullet at the spread's offset
		Projectile  // A_FireProjectile (and A_FireCustomMissile): pellets and damage are not used
	}

	Weapon weap;
	int kind;
	class<Actor> missile;        // A projectile's class, or A_FireBullets' missile; null for none
	int gunPellets;
	double gunDamage, gunSpreadXY, gunSpreadZ;
	int pellets;                 // Bullets this call fires
	double damage;               // Each bullet's damage before Doom's 1-3 roll; a fraction rounds up with its chance
	double spreadXY, spreadZ;
	// Hitscan shots only: bullets fired after the ones above, with the same damage, each at a random offset within
	// ± extraSpread (on top of the fixed offset for an Explicit shot). 0 unless an ammo adds them (Gemini Rounds).
	int extra;
	double extraSpreadXY, extraSpreadZ;

	// One bullet's damage: Doom's roll (unless the gun asked for none) on this shot's damage.
	int PelletDamage(bool roll)
	{
		return RolledDamage(roll ? random[cabullet](1, 3) : 1);
	}

	// The same for a roll already made (Doom's own guns roll with their own random numbers).
	int RolledDamage(int roll)
	{
		double d = damage * roll;
		int whole = int(d);
		if (d > whole && frandom[DDShot](0, 1) < d - whole) whole++;
		return whole;
	}

	// Where a hitscan shot goes, for an item that holds its bullets back (pellets 0) and fires its own later in
	// the tic with FireBullet. Unset (shooter null) for projectile shots.
	Actor shooter;
	double angle, slope, range; // the aim (after autoaim) and the range
	class<Actor> puff;
	int laflags;
	bool roll;                  // Doom's 1-3 roll on each bullet (no FBF_NORANDOM)
	int layer;                  // the weapon layer (PSprite) that fired it: each hand of a two-handed gun has its own

	void SetAim(Actor shooter, double angle, double slope, double range, class<Actor> puff, int laflags, bool roll, int layer)
	{
		self.shooter = shooter;
		self.angle = angle;
		self.slope = slope;
		self.range = range;
		self.puff = puff;
		self.laflags = laflags;
		self.roll = roll;
		self.layer = layer;
	}

	// Fires one bullet of this shot, offset from its aim by degrees, doing exactly this damage. Returns the puff.
	Actor FireBullet(double angleOfs, double slopeOfs, int dmg)
	{
		if (!shooter) return null;
		FTranslatedLineTarget t;
		return shooter.LineAttack(angle + angleOfs, range, slope + slopeOfs, dmg, 'Hitscan', puff, laflags, t);
	}
}
