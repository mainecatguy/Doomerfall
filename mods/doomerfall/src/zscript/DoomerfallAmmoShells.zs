// Shells that change what each barrel fires (card ammotypes/02, owner 2026-12-13): Steel Slugs, Dwemer Centurion
// Slugs, Fine Buckshot (Moonstone), Adamantium Penetrators and Ebony Sand. Part of the ammo and material code
// (DoomerfallAmmoShots.zs).
//
// The total damage of each shell is Daggerfall's bonus for it (DoomerfallAmmoTiers.cs, Own), which multiplies every hit
// with the gun material, skills and attributes as before. The effects here only share out one pull's blast: the slugs,
// pellets or grains together do exactly the damage the gun's pellets would have done with Regular Shells (each pellet's
// damage, Doom's 1-3 roll included, is rolled and summed), at the shell's own spread. Ebony Sand then loses damage with
// distance.
//
// One pull of the trigger: DRLA fires a pull either as one A_FireBullets call of every pellet, or as many one-pellet
// calls in the same tic (the Assault and Heavy shotguns), and a Quad Shotgun fires all four barrels in one call. So each
// call is held back (its pellets set to 0, its damage rolled and added to the pull), and the pull is fired at the end of
// the player's tic by DoomerfallShellPulls, an item on the player, which thinks after the player. A barrel is a shell:
// the barrels of a pull are the shells its gun's magazine lost in that tic (a Double Shotgun firing one barrel uses 1,
// both 2, a Quad Shotgun 4), so barrels are never combined. Each weapon layer (each hand of a two-handed gun) is its own
// pull.
class DoomerfallShellEffect : DoomerfallAmmoEffect
{
	override int AmmoType() { return 1; } // shells
	override int Tier() { return -1; }    // the base of the shells below, no ammo of its own (never registered)

	// How many bullets a pull fires, from its pellets (after the Shotguns skill's extra pellets) and barrels.
	virtual int Projectiles(int pellets, int barrels) { return pellets; }
	// One direction's spread (width or height, separately), in degrees, from the gun's (after the Shotguns skill).
	virtual double Spread(double s) { return s; }
	virtual bool Sand() { return false; }

	override void Shoot(DDShot shot) { DoomerfallShellPulls.Hold(shot, self); }

	// Shots these shells do not change (projectile shotguns, the Jackhammer's fixed pattern, the Quad Shotgun's close
	// blast) keep the material's general bonus (DoomerfallAmmoTiers.cs table) in place of the shell's own total, which
	// Daggerfall applies to every hit: OldBonus is the first, OwnBonus the second.
	virtual double OldBonus() { return 0; }
	virtual double OwnBonus() { return 0; }
	override double Unreached() { return (1 + OldBonus()) / (1 + OwnBonus()); }

	// "less degrees less, but at least atLeast of the gun's own" (owner, 2026-12-13: exactly as written).
	static double Tighter(double s, double less, double atLeast) { return max(s - less, s * atLeast); }
}

// 120% total (Daggerfall): 1 slug a barrel, much tighter.
class DoomerfallSteelSlugs : DoomerfallShellEffect
{
	override int Tier() { return 1; }
	override double OldBonus() { return 0.20; }
	override double OwnBonus() { return 0.20; }
	override int Projectiles(int pellets, int barrels) { return barrels; }
	override double Spread(double s) { return Tighter(s, 5, 0.25); }
}

// 135% total: 2 slugs a barrel, tighter.
class DoomerfallCenturionSlugs : DoomerfallShellEffect
{
	override int Tier() { return 4; }
	override double OldBonus() { return 0.50; }
	override double OwnBonus() { return 0.35; }
	override int Projectiles(int pellets, int barrels) { return 2 * barrels; }
	override double Spread(double s) { return Tighter(s, 4, 0.35); }
}

// 130% total: twice the pellets, the gun's own spread.
class DoomerfallFineBuckshot : DoomerfallShellEffect
{
	override int Tier() { return 3; }
	override double OldBonus() { return 0.35; }
	override double OwnBonus() { return 0.30; }
	override int Projectiles(int pellets, int barrels) { return 2 * pellets; }
}

// 120% total: half the pellets, rounded up, never fewer than the barrels; a little tighter.
class DoomerfallAdamantiumPenetrators : DoomerfallShellEffect
{
	override int Tier() { return 5; }
	override double OldBonus() { return 0.60; }
	override double OwnBonus() { return 0.20; }
	override int Projectiles(int pellets, int barrels) { return max(barrels, (pellets + 1) / 2); }
	override double Spread(double s) { return Tighter(s, 2, 0.6); }
	override int Pierce() { return 1; } // passes into 1 more enemy, at full damage (DoomerfallAmmoHits.zs)
}

// 400% total up close: 10 grains for each pellet, fired as at most HITS real hits a pull, each worth several grains (the
// card allows it: ten times the pellets of a big shotgun would be hundreds of hits). Twice as wide and tall, adding at
// most 4.5 degrees to either, and at least MINSPREAD so a gun with no height spread is not a flat line.
class DoomerfallEbonySand : DoomerfallShellEffect
{
	const GRAINS = 10;
	const HITS = 120;
	const MINSPREAD = 1.0;

	override int Tier() { return 8; }
	override double OldBonus() { return 1.00; }
	override double OwnBonus() { return 3.00; }
	override int Projectiles(int pellets, int barrels) { return clamp(GRAINS * pellets, barrels, max(barrels, HITS)); }
	override double Spread(double s) { return max(MINSPREAD, s + min(s, 4.5)); }
	override bool Sand() { return true; }

	// The share of its damage a grain keeps at this distance (Doom units, 30 to a metre): full up to 6 m, 75% at 12,
	// half at 18, 33% at 24, none from 36, in straight lines between (owner, 2026-12-13).
	static double Falloff(double d)
	{
		static const double At[] = { 180, 360, 540, 720, 1080 };
		static const double Keep[] = { 1, 0.75, 0.5, 0.33, 0 };
		if (d <= At[0]) return 1;
		for (int i = 1; i < 5; i++)
			if (d <= At[i]) return Keep[i - 1] + (Keep[i] - Keep[i - 1]) * (d - At[i - 1]) / (At[i] - At[i - 1]);
		return 0;
	}
}

// One pull being held back: the calls of one weapon layer in one tic.
class DoomerfallShellPull play
{
	DoomerfallShellEffect effect;
	DDShot aim;      // the pull's first call: where it goes, its puff and range
	int layer;
	int pellets;     // after the Shotguns skill
	int blast;       // the damage all those pellets would have done, each rolled as Doom rolls it
	double spreadXY, spreadZ;
}

// On the player once a shell with an effect is fired: fires the held pulls after the player's tic.
class DoomerfallShellPulls : Inventory
{
	Default
	{
		Inventory.MaxAmount 1;
		+INVENTORY.UNDROPPABLE
		+INVENTORY.UNTOSSABLE
		+INVENTORY.UNCLEARABLE
	}

	Array<DoomerfallShellPull> held;
	Weapon lastGun;          // the held gun at the end of the last tic, and its magazine (-1: none)
	int lastMag;
	class<Weapon> knownGun;  // the last gun whose barrels were measured, and how many
	int knownBarrels;

	static int Mag(Weapon w) { return (w && w.Ammo1) ? w.Ammo1.Amount : -1; }

	// Holds one call of a pull back. Projectile shots, bullets with a missile, and short-range calls (DRLA's close
	// impact blasts, such as the Quad Shotgun's) fire as they are.
	static void Hold(DDShot shot, DoomerfallShellEffect e)
	{
		// Fixed-pattern shots (FBF_EXPLICITANGLE, the Jackhammer) also fire as they are, until the owner decides how
		// these shells fire from a pattern.
		if (shot.kind == DDShot.Projectile || shot.kind == DDShot.Explicit || !shot.shooter || shot.missile || shot.pellets <= 0 || shot.range < PLAYERMISSILERANGE)
			return;
		let mo = shot.shooter;
		let me = DoomerfallShellPulls(mo.FindInventory("DoomerfallShellPulls"));
		if (!me)
		{
			mo.GiveInventory("DoomerfallShellPulls", 1);
			me = DoomerfallShellPulls(mo.FindInventory("DoomerfallShellPulls"));
			if (!me) return;
			me.lastGun = shot.weap; // first pull: the magazine as it is now (before a take that follows the shots)
			me.lastMag = Mag(shot.weap);
		}
		DoomerfallShellPull p = null;
		for (int i = 0; i < me.held.Size() && !p; i++)
			if (me.held[i].layer == shot.layer) p = me.held[i];
		if (!p)
		{
			p = new("DoomerfallShellPull");
			p.effect = e;
			p.aim = shot;
			p.layer = shot.layer;
			me.held.Push(p);
		}
		for (int i = 0; i < shot.pellets; i++) p.blast += shot.PelletDamage(shot.roll);
		p.pellets += shot.pellets;
		p.spreadXY = max(p.spreadXY, abs(shot.spreadXY));
		p.spreadZ = max(p.spreadZ, abs(shot.spreadZ));
		shot.pellets = 0; // fired below instead
	}

	override void Tick()
	{
		Super.Tick();
		if (!Owner || !Owner.player) { held.Clear(); return; }
		let gun = Owner.player.ReadyWeapon;
		int mag = Mag(gun);
		if (held.Size() > 0)
		{
			int used = (gun && gun == lastGun && lastMag >= 0 && mag >= 0) ? lastMag - mag : 0;
			int each = used / held.Size();
			for (int i = 0; i < held.Size(); i++) Fire(held[i], each > 0 ? each : Barrels(held[i].aim.weap));
			if (each > 0 && gun) { knownGun = gun.GetClass(); knownBarrels = each; }
			held.Clear();
		}
		lastGun = gun;
		lastMag = mag;
	}

	// The barrels of a pull that used no shell from the magazine this tic (a free shot, or a gun that takes its
	// shells in another tic): this gun's last measured pull, else its ammo use.
	int Barrels(Weapon w)
	{
		if (!w) return 1;
		if (knownGun == w.GetClass() && knownBarrels > 0) return knownBarrels;
		return max(1, w.AmmoUse1);
	}

	void Fire(DoomerfallShellPull p, int barrels)
	{
		let e = p.effect;
		let a = p.aim;
		bool sand = e.Sand();
		DoomerfallAmmoBullet.MarkHitscan(a); // these hits carry the shell's own total (Unreached)
		int n = max(1, e.Projectiles(p.pellets, barrels));
		double sx = e.Spread(p.spreadXY), sz = e.Spread(p.spreadZ);
		double carry = 0;
		int dealt = 0;
		for (int i = 0; i < n; i++)
		{
			double ao = sx * Random2[DDShells]() / 255.;
			double so = sz * Random2[DDShells]() / 255.;
			int dmg;
			if (sand)
			{
				carry += double(p.blast) / n * DoomerfallEbonySand.Falloff(Distance(a, ao, so));
				dmg = i == n - 1 ? int(round(carry)) : int(carry);
				carry -= dmg;
			}
			else
			{
				dmg = p.blast / n + (i < p.blast % n ? 1 : 0);
			}
			ProjectileTagger.TagFired(a.FireBullet(ao, so, dmg), a.shooter); // fired outside the gun's action: no spawn parent names it
			dealt += dmg;
		}
		DDLog.Debug(String.Format("SHELLPULL %s %s layer %d barrels %d pellets %d blast %d -> %d bullets, %d damage, spread %.3f x %.3f (gun %.3f x %.3f)",
			a.weap ? a.weap.GetClassName() : 'None', e.GetClassName(), p.layer, barrels, p.pellets, p.blast, n, dealt, sx, sz, p.spreadXY, p.spreadZ));
	}

	// How far a bullet from this aim and offset goes before it hits something.
	static double Distance(DDShot a, double ao, double so)
	{
		let mo = a.shooter;
		double z = mo.Height * 0.5 - mo.Floorclip;
		let pp = PlayerPawn(mo);
		if (pp && mo.player) z += pp.AttackZOffset * mo.player.crouchfactor;
		FLineTraceData d;
		if (!mo.LineTrace(a.angle + ao, a.range, a.slope + so, 0, z, 0, 0, d)) return a.range;
		return d.Distance;
	}
}
