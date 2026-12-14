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
// A shot fired as a projectile (DDShot.Projectile) keeps its count and damage: a projectile's damage is its own actor's,
// and the hook cannot add projectiles. A rail (A_RailAttack) never reaches the hook. Hits the hook did not make (a
// projectile, its explosion, a rail) keep the tier's old damage bonus instead (OldBonus, DoomerfallPowderPause.AddHit),
// since Daggerfall no longer adds it for these three. Black Powder still pauses such a gun.
//
// Flat skill bonuses are not multiplied by the extra bullets (owner): the Pistols pool is taken by the first hit of a
// shot (DoomerfallPistols.zs already), and the Automatics band's flat damage is taken by one hit of each round fired
// (TakesFlat, asked by DoomerfallAutomatics.AddHit).
// Not abstract: DoomerfallAmmoShots.FindEffects makes one of every effect class, and skips this one by its tier of -1.
class DoomerfallAmmoBullet : DoomerfallAmmoEffect
{
	override int AmmoType() { return 0; } // bullets
	override int Tier() { return -1; }

	// The tier's bonus from before this card (DoomerfallAmmoTiers.cs table: Moonstone +35%, Orichalcum +70%, Ebony
	// +100%), for hits the shot hook does not reach.
	virtual double OldBonus() { return 0; }
	override double Unreached() { return 1 + OldBonus(); } // Daggerfall gives these three no bonus of their own

	// A hitscan shot of the held gun went through the hook this tic: its hits carry the ammo's own damage.
	static void MarkHitscan(DDShot shot)
	{
		if (shot.kind == DDShot.Projectile) return;
		let r = Record(shot.weap);
		if (r) r.hookTic = level.maptime;
	}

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
	override double OldBonus() { return 0.35; }

	override void Shoot(DDShot shot)
	{
		MarkHitscan(shot);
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
	override double OldBonus() { return 0.70; }

	override void Shoot(DDShot shot)
	{
		MarkHitscan(shot);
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
	override double OldBonus() { return 1.00; }
	override int Pierce() { return 1; } // passes into 1 more enemy (DoomerfallAmmoHits.zs)

	override void Shoot(DDShot shot)
	{
		MarkHitscan(shot);
		if (shot.kind == DDShot.Projectile)
		{
			// A modpack DRLA drops (DroppedRL...Mod) is fired as a projectile but is no shot.
			if (!shot.missile) return;
			String m = shot.missile.GetClassName();
			if (m.Left(7) ~== "Dropped") return;
		}
		else shot.damage *= Damage;
		let r = Record(shot.weap);
		if (r && r.Shot(shot.weap, shot.kind != DDShot.Projectile))
		{
			shot.pellets = 0; // the gun came round to fire again inside one animation: no bullet, its round given back
			shot.extra = 0;
		}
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
// A gun that comes round to fire again before any A_ReFire (DRLA's Chaingun fires two bullets per cycle) ends its cycle
// there: that later shot fires nothing, its round is given back, and the gun goes to its idle frame.
// The pause ends early when the gun changes, the owner dies, the gun reloads (its magazine grows) or it has lasted 5
// seconds. The gun's own speed, which perks read, is unchanged.
class DoomerfallPowderPause : DoomerfallHitPart
{
	int hookTic;     // the last tic a hitscan shot of the held gun went through the hook (MarkHitscan)

	// A hit by something the loaded ammo's effect did not make: a projectile, its explosion, or a puff in a tic when the
	// hook made none (a rail's). It takes the ammo's Unreached factor, as a multiplier like Daggerfall's ammo bonus: for a
	// tagged shot the one of the ammo that fired it (DoomerfallShotTag.unreached), else the held gun's. Shells too. Given with the shot item (DoomerfallAmmoShots.WorldTick), so it is there before any shot.
	override void AddHit(DoomerfallDamagePool pool, int damage, Actor inflictor, Actor victim, int flags)
	{
		if (!owner || !owner.player || !inflictor) return;
		// The pool asks only for the owner's own hits; a rail's puff does not carry the owner as its target.
		class<Weapon> firedBy; int skill; DoomerfallShotTag tag;
		DoomerfallShots.Find(owner, inflictor, firedBy, skill, tag);
		// The hook's own bullets: the ammo's damage is in them.
		if (!tag && (inflictor.bIsPuff || inflictor == owner) && hookTic == level.maptime) return;
		double factor = !tag ? DoomerfallAmmoShots.UnreachedBy(owner.player.ReadyWeapon) : tag.unreached > 0 ? tag.unreached : 1;
		if (factor == 1) return;
		pool.AddMore(factor);
		DDLog.Debug(String.Format("AMMOBULLET old bonus x%.2f on a hit by %s", factor, inflictor.GetClassName()));
	}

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
	int lastAmmo;    // the gun's first ammo after its last bullet, to give back a held-back shot's round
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
	// Returns true when this shot is to fire nothing: the gun's animation came round to fire again in a later tic
	// without passing A_ReFire (DRLA's Chaingun fires two bullets per cycle). That is where its one shot's cycle ends:
	// the round it just used is given back and the gun goes to its idle frame. A bullet fired as a projectile cannot be
	// held back (cancel false), so it fires and the cycle goes on.
	bool Shot(Weapon w, bool cancel)
	{
		if (phase == Playing && gun == w)
		{
			if (level.maptime == shotTic || !cancel) { mag = min(mag, Magazine(w)); lastAmmo = AmmoLeft(w); return false; }
			int used = lastAmmo - AmmoLeft(w);
			if (used > 0) w.Ammo1.Amount = min(w.Ammo1.MaxAmount, w.Ammo1.Amount + used); // not GiveInventory: skills that double ammo pickups would double it
			mag = Magazine(w);
			EndCycle(owner.player, false, "came round to fire again");
			return true;
		}
		gun = w;
		phase = Playing;
		phaseTic = level.maptime;
		// Before the first shot this record did not watch the gun: its animation counts from now.
		// A gun that fired in the tic it came back to its ready frame was never seen ready: it starts now.
		startTic = (readyTic > 0 && readyTic >= shotTic) ? clamp(readyTic + 1, level.maptime - MaxAnim, level.maptime) : level.maptime;
		shotTic = level.maptime;
		mag = Magazine(w);
		lastAmmo = AmmoLeft(w);
		let p = owner.player;
		markedRefire = p.refire == 0;
		if (markedRefire) p.refire = 1; // the held gun's own refire count from here; A_ReFire resets it
		DDLog.Debug(String.Format("POWDER shot %s tic %d animation from %d", w.GetClassName(), level.maptime, startTic));
		return false;
	}

	int AmmoLeft(Weapon w)
	{
		return (w && w.AmmoType1) ? owner.CountInv(w.AmmoType1) : 0;
	}

	// The shot's cycle is over: the gun goes on its idle frame (unless it is there already) and the trigger stays hidden
	// for as long again.
	void EndCycle(PlayerInfo p, bool ready, String why)
	{
		if (ready && markedRefire && p.refire == 1) p.refire = 0; // never refired: give back the 0 it had
		let idle = ready ? null : gun.GetReadyState();
		if (idle) p.SetPsprite(PSP_WEAPON, idle); // its idle frame now
		int anim = level.maptime - startTic;
		pauseEnd = level.maptime + anim;
		phase = Pausing;
		DDLog.Debug(String.Format("POWDER cycle %s tic %d animation %d tics (%s), trigger back at %d", gun.GetClassName(),
			level.maptime, anim, why, pauseEnd));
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
			EndCycle(p, ready, ready ? "ready" : "refire");
			ready = p.WeaponState & WF_WEAPONREADY;
		}
		if (ready) readyTic = level.maptime;
	}
}
