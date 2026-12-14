// The bullets card (ammotypes bullets): Gemini Rounds (Moonstone), Orichalcum Small Gauge and Ebony Black Powder, as
// effects of the loaded ammo (DoomerfallAmmoShots.zs). 100% is the same gun with Regular Bullets. Their damage replaces
// the tier's ammo bonus (Daggerfall gives these three no bonus of their own, DoomerfallAmmoTiers.cs Own); gun material,
// skills and attributes still multiply it as they do for every bullet.
//
//   Gemini Rounds    two bullets from each round, 70% each (140%). The first flies as the gun's own bullet; the second
//                    at the gun's own spread plus a quarter of the Shotgun's (1.625 degrees wider, 0.75 taller).
//   Small Gauge      a small shell: 5 pellets from each round, 37% each (185%), at the Shotgun's spread (6.5 x 3).
//   Black Powder     one bullet, 340%, and the gun pauses between shots: it plays its firing animation for one shot, then
//                    shows its idle frame for at least as long as that took, then may fire again (DoomerfallPowderPause).
//
// A shot fired as a projectile (DDShot.Projectile) keeps its count and damage: a projectile's damage is its own actor's.
// Black Powder still pauses such a gun.
//
// Flat skill bonuses are not multiplied by the extra bullets (owner): the Pistols pool is taken by the first hit of a
// shot (DoomerfallPistols.zs already), and the Automatics band's flat damage is taken by one hit of each round fired
// (TakesFlat, asked by DoomerfallAutomatics.AddHit).
// Not abstract: DoomerfallAmmoShots.FindEffects makes one of every effect class, and skips this one by its tier of -1.
class DoomerfallAmmoBullet : DoomerfallAmmoEffect
{
	override int AmmoType() { return 0; } // bullets
	override int Tier() { return -1; }

	// The player's round and pause record, given on first use.
	static DoomerfallPowderPause Record(Weapon w)
	{
		let mo = w ? w.owner : null;
		if (!mo || !mo.player) return null;
		let r = DoomerfallPowderPause(mo.FindInventory("DoomerfallPowderPause"));
		if (!r) { mo.GiveInventory("DoomerfallPowderPause", 1); r = DoomerfallPowderPause(mo.FindInventory("DoomerfallPowderPause")); }
		return r;
	}

	// This call is one round split into several bullets: the Automatics flat damage goes to one of their hits only.
	static void SplitRound(DDShot shot)
	{
		let r = Record(shot.weap);
		if (r) { r.roundTic = level.maptime; r.flatTaken = false; }
	}

	// Whether this hit by the owner may take a flat per-round bonus: always, unless it is a further hit of a round that
	// was split into several bullets in this tic (hitscan bullets hit inside the call that fired them).
	static bool TakesFlat(Actor owner)
	{
		let r = owner ? DoomerfallPowderPause(owner.FindInventory("DoomerfallPowderPause")) : null;
		if (!r || r.roundTic != level.maptime) return true;
		if (r.flatTaken) return false;
		r.flatTaken = true;
		return true;
	}

	static void Log(DDShot shot, String what)
	{
		DDLog.Debug(String.Format("AMMOBULLET %s tic %d kind %d: %s pellets %d extra %d damage %.2f spread %.3f x %.3f extra spread %.3f x %.3f",
			shot.weap ? shot.weap.GetClassName() : 'None', level.maptime, shot.kind, what, shot.pellets, shot.extra, shot.damage,
			shot.spreadXY, shot.spreadZ, shot.extraSpreadXY, shot.extraSpreadZ));
	}
}

// Gemini Rounds (Moonstone): 2 bullets, 70% each.
class DoomerfallGeminiRounds : DoomerfallAmmoBullet
{
	const Each = 0.70;
	const AddXY = 1.625; // a quarter of the Shotgun's 6.5 x 3
	const AddZ = 0.75;

	override int Tier() { return 3; }

	override void Shoot(DDShot shot)
	{
		if (shot.kind == DDShot.Projectile) return;
		shot.damage *= Each;
		shot.extra = shot.pellets; // each bullet the gun fires gets its twin
		// An Explicit shot's bullets sit at a fixed offset; the twin goes there too, within the quarter Shotgun spread.
		bool fixed = shot.kind == DDShot.Explicit;
		shot.extraSpreadXY = (fixed ? 0. : shot.spreadXY) + AddXY;
		shot.extraSpreadZ = (fixed ? 0. : shot.spreadZ) + AddZ;
		SplitRound(shot);
		Log(shot, "gemini");
	}
}

// Orichalcum Small Gauge: a small shell of 5 pellets, 37% each, at the Shotgun's spread.
class DoomerfallSmallGauge : DoomerfallAmmoBullet
{
	const Pellets = 5;
	const Each = 0.37;
	const SpreadXY = 6.5; // DRLA's (and Doom's) Shotgun
	const SpreadZ = 3.0;

	override int Tier() { return 6; }

	override void Shoot(DDShot shot)
	{
		if (shot.kind == DDShot.Projectile) return;
		shot.damage *= Each;
		if (shot.kind == DDShot.Explicit)
		{
			// A bullet at a fixed offset stays there; its other 4 pellets spread around it.
			shot.extra = shot.pellets * (Pellets - 1);
			shot.extraSpreadXY = SpreadXY;
			shot.extraSpreadZ = SpreadZ;
		}
		else
		{
			shot.pellets *= Pellets;
			shot.spreadXY = SpreadXY;
			shot.spreadZ = SpreadZ;
		}
		SplitRound(shot);
		Log(shot, "small gauge");
	}
}

// Ebony Black Powder: one bullet at 340%, and the pause between shots.
class DoomerfallBlackPowder : DoomerfallAmmoBullet
{
	const Damage = 3.40;

	override int Tier() { return 8; }

	override void Shoot(DDShot shot)
	{
		if (shot.kind == DDShot.Projectile)
		{
			// A modpack DRLA drops (DroppedRL...Mod) is fired as a projectile but is no shot.
			if (!shot.missile) return;
			String m = shot.missile.GetClassName();
			if (m.Left(7) ~== "Dropped") return;
		}
		else shot.damage *= Damage;
		let r = Record(shot.weap);
		if (r) r.Shot(shot.weap);
		Log(shot, "black powder");
	}
}

// On the player once a split round or a Black Powder shot was fired. Holds the round being split (TakesFlat) and Black
// Powder's pause.
//
// The pause hides the trigger from the gun (only while its frames tick and the trigger is checked, the engine's
// Inventory.DD_AroundWeapon; everything else still sees the real buttons) from the shot on. The shot's animation is
// the gun's own firing cycle: from the shot to the frame where the held gun would fire again (A_ReFire, which with the
// trigger hidden resets player.refire; the shot sets refire to 1 so that moment shows). The trigger then stays hidden
// for as many tics again, on its idle frame: at that A_ReFire the gun is put on its ready state, skipping what it would
// play when the trigger is let go (a Chaingun's or Minigun's wind-down, a pistol's recovery frames). So a gun held down
// fires at half its speed. A gun that never calls A_ReFire counts its animation up to its ready frame instead.
// DRLA's Chaingun fires two bullets per cycle, so it fires them as a pair.
// The pause ends early when the gun changes, the owner dies, the gun reloads (its magazine grows) or it has lasted 5
// seconds. The gun's own speed, which perks read, is unchanged.
class DoomerfallPowderPause : Inventory
{
	const MaxTics = 5 * TICRATE;
	const MaxAnim = 3 * TICRATE;
	enum EPhase { Idle, Playing, Pausing }

	int roundTic;    // the tic of the last split round (DoomerfallAmmoBullet.SplitRound)
	bool flatTaken;  // a hit of that round took the flat bonus

	int phase;
	Weapon gun;
	int startTic;    // when the shot's animation began: the tic after the gun was last on its ready frame
	int phaseTic;    // when the pause began, for the 5 second limit
	int pauseEnd;    // the first tic the trigger is seen again
	int readyTic;    // the last tic the gun ended on its ready frame
	int mag;         // the magazine since the shot: a rise is a reload
	bool markedRefire; // the shot set player.refire to 1 to see the gun's A_ReFire
	int shotTic;     // the tic of the last Black Powder shot's first bullet
	bool hidden, heldDown;
	int hiddenButtons;

	Default
	{
		Inventory.MaxAmount 1;
		+INVENTORY.UNDROPPABLE
		+INVENTORY.UNTOSSABLE
		+INVENTORY.UNCLEARABLE
	}

	int Magazine(Weapon w)
	{
		return (w && w.AmmoType1 && w.AmmoType2) ? owner.CountInv(w.AmmoType1) : 0;
	}

	// A Black Powder shot of the held gun. Further shots of the same animation keep it going.
	void Shot(Weapon w)
	{
		if (phase == Playing && gun == w) { mag = min(mag, Magazine(w)); return; }
		gun = w;
		phase = Playing;
		phaseTic = level.maptime;
		// Before the first shot this record did not watch the gun: its animation counts from now.
		// A gun that fired in the tic it came back to its ready frame was never seen ready: it starts now.
		startTic = (readyTic > 0 && readyTic >= shotTic) ? clamp(readyTic + 1, level.maptime - MaxAnim, level.maptime) : level.maptime;
		shotTic = level.maptime;
		mag = Magazine(w);
		let p = owner.player;
		markedRefire = p.refire == 0;
		if (markedRefire) p.refire = 1; // the held gun's own refire count from here; A_ReFire resets it
		DDLog.Debug(String.Format("POWDER shot %s tic %d animation from %d", w.GetClassName(), level.maptime, startTic));
	}

	override void DD_AroundWeapon(bool after)
	{
		let p = owner ? owner.player : null;
		if (!p || p.mo != owner) return;
		if (!after)
		{
			hidden = false;
			if (phase == Idle) return;
			int m = Magazine(gun);
			bool reloaded = m > mag;
			mag = min(mag, m);
			if (p.ReadyWeapon != gun || p.PendingWeapon != WP_NOCHANGE || owner.health <= 0 || reloaded
				|| level.maptime - phaseTic > MaxTics || (phase == Pausing && level.maptime >= pauseEnd))
			{
				DDLog.Debug(String.Format("POWDER end %s tic %d%s", gun ? gun.GetClassName() : 'None', level.maptime, reloaded ? " (reload)" : ""));
				phase = Idle;
				return;
			}
			hiddenButtons = p.cmd.buttons & BT_ATTACK;
			heldDown = p.attackdown;
			p.cmd.buttons &= ~BT_ATTACK;
			hidden = true;
			return;
		}
		if (hidden)
		{
			p.cmd.buttons |= hiddenButtons;
			if (heldDown) p.attackdown = true; // a gun that needs a fresh pull still needs one after the pause
			hidden = false;
		}
		bool ready = p.WeaponState & WF_WEAPONREADY;
		if (phase == Playing && p.ReadyWeapon == gun && (p.refire == 0 || ready))
		{
			// The gun reached A_ReFire (refire reset) or, failing that, its ready frame.
			if (ready && markedRefire && p.refire == 1) p.refire = 0; // never refired: give back the 0 it had
			let idle = ready ? null : gun.GetReadyState();
			if (idle) { p.SetPsprite(PSP_WEAPON, idle); ready = p.WeaponState & WF_WEAPONREADY; } // its idle frame now
			int anim = level.maptime - startTic;
			pauseEnd = level.maptime + anim;
			phase = Pausing;
			DDLog.Debug(String.Format("POWDER cycle %s tic %d animation %d tics (%s), trigger back at %d", gun.GetClassName(),
				level.maptime, anim, ready ? "ready" : "refire", pauseEnd));
		}
		if (ready) readyTic = level.maptime;
	}
}
