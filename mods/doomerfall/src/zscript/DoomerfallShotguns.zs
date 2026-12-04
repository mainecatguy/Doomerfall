// The Shotguns skill in Doom (the Shotguns perks card). Daggerfall sends the live skill in the character sheet; Doom's
// shared rules (DoomerfallRules.zs, Shot*) turn it into the numbers below, and this applies them to guns whose skill is
// Shotguns (DoomerfallWeaponCategory.SkillSlotOf): stock Doom's Shotgun and Super Shotgun, or a DRLA shotgun. Without a
// Daggerfall character every rule reads off, so a Doom-only game is unchanged.
//
//   damage bonus   every pellet from the gun does +x% (0 to 75%).
//   narrower spread (20% at 25) every pellet's angle and pitch offset from the aim is x% smaller, for every spread
//                  shot of the gun: the engine asks Inventory.ModifySpread (stock A_FireShotgun and A_FireShotgun2, and
//                  A_FireBullets and A_FireProjectile, which DRLA's hitscan and projectile shotguns use).
//   faster reload  (35% at 100; owner, 2026-12-02) reload frames are shortened by x% in whole tics: each frame's tics times x% are added to a running
//                  total, and each frame loses the whole tics of that total (never below 1 tic, and 0-tic frames stay
//                  0), so over a reload the cut comes to x% of the frames longer than 1 tic. A reload is a DRLA gun's
//                  reload (the player pressed reload, fired with an empty magazine, or DRLA's autoreload took over after
//                  the shot that emptied it), or, for a gun with no Reload state such as stock Doom's, everything after
//                  the frame that fired (the pump or the reload) until the gun is ready again.
//   more pellets   each spread shot fires x% more pellets (the engine asks Inventory.ModifyPellets); fractions round up
//                  with their chance, so a 1-pellet call such as the DRLA Assault Shotgun's gets 2 pellets half the time.
//   knockback      once per shot (all pellets that hit an enemy in one tic), the enemy is pushed away from the player:
//                  BaseKnock units/tic x the rule's strength x (pellets that hit / RefPellets x the pellet bonus, at
//                  most 1) x sqrt(100 / mass) (at most 1, so bigger enemies move less) x the gun's knock factor
//                  (DoomerfallShotgunRates: 1 for the Double Shotgun, more for a gun that truly fires slower, less for
//                  a faster one). A clear shove staggers (pain state). If the enemy's flight is stopped by a wall it takes up to the rule's slam damage, scaled by
//                  its speed then over the strongest launch; if it is stopped by another actor, both take up to the
//                  collision damage the same way. Once per shot each. Both are read at the shove's strength from before
//                  the owner's extra distance (SlamKnock), so the longer slide changes neither: see Fly.
//
// Only hits from a Shotguns gun count, by the shared shot tag (DoomerfallShots.zs): a hitscan pellet's puff lands in the
// tic it is fired, so it is the held gun's; a projectile pellet carries the tag of the gun that fired it.
class DoomerfallShotguns : StaticEventHandler
{
	const SkillShotguns = DoomerfallRules.SkillShotguns;
	const ShotDamageBp = DoomerfallRules.ShotDamageBp;
	const ShotReloadBp = DoomerfallRules.ShotReloadBp;
	const ShotSpreadBp = DoomerfallRules.ShotSpreadBp;
	const ShotPelletBp = DoomerfallRules.ShotPelletBp;
	const ShotKnockBp = DoomerfallRules.ShotKnockBp;
	const ShotSlamDamage = DoomerfallRules.ShotSlamDamage;
	const ShotCollideDamage = DoomerfallRules.ShotCollideDamage;

	// Units per tic at strength 10000 with every pellet of a Double Shotgun blast hitting a 100-mass enemy. Doom's ground
	// friction (x0.90625 a tic) stops a shove after about 10.7 x its speed, and Doomerfall's world is 0.75 Doom units per
	// Daggerfall unit (40 to a meter), about 9.1 units to a foot. The owner's extra 10 feet at 75 (20 at 100), on top of
	// Doom's own pellet push, is ~91 (~183) units.
	const BaseKnock = 8.65;
	// The shove strength slam and collision damage are measured on: BaseKnock as it was before the owner's 10/20 feet,
	// which changed the distance only. Wall damage is a separate question, still open with the owner.
	const SlamKnock = 4.3;
	const Friction = 0.90625;            // Doom's ground friction: a slide loses (1 - this) x the distance in speed.
	const RefPellets = 14.;              // A DRLA Double Shotgun blast: the full share.
	const StaggerSpeed = BaseKnock / 4;  // Shoves at least this fast stagger (a quarter of a full Double Shotgun shove).
	const MinSpeed = BaseKnock / 32;     // Slower shoves are skipped.
	const FlightTics = 35;               // Watch a knocked enemy this long for a slam.

	// A perk rule's value (DoomerfallRules.Get: Doom applies the rule to Daggerfall's character sheet), 0 if off.
	clearscope static int Rule(int index)
	{
		return DoomerfallRules.Get(index);
	}

	clearscope static bool IsShotgun(Weapon w)
	{
		return w && DoomerfallWeaponCategory.SkillSlotOf(w) == SkillShotguns;
	}

	// x * factor, rounding the fraction up with its chance.
	static int Scale(int x, double factor)
	{
		double y = x * factor;
		int whole = int(y);
		if (frandom[DoomerfallShotguns](0, 1) < y - whole) whole++;
		return max(1, whole);
	}

	// Perk log lines: always in the log, capped unless dd_perklog is on (tests).
	int logged;
	static void Log(String msg)
	{
		let h = DoomerfallShotguns(StaticEventHandler.Find("DoomerfallShotguns"));
		let all = CVar.FindCVar("dd_perklog");
		if (!h || (h.logged >= 200 && !(all && all.GetBool()))) return;
		h.logged++;
		DDLog.Debug(String.Format("shotguns: %s", msg));
	}

	// Whether damage through this inflictor came from a Shotguns gun of this player (DoomerfallShots.Find: the held gun for
	// a hitscan pellet's puff, the shot's tag for a projectile pellet, its explosion and anything it spawned, so a Plasma
	// Shotgun ball that lands after a switch still counts). Doom saves keep the tags.
	static bool FromGun(Actor player, Actor inflictor)
	{
		class<Weapon> gun;
		int skill;
		DoomerfallShotTag tag;
		return DoomerfallShots.Find(player, inflictor, gun, skill, tag) && skill == SkillShotguns;
	}

	// Pellets that hit each enemy this tic, and who fired them.
	Array<Actor> hitVictims;
	Array<Actor> hitShooters;
	Array<int> hitPellets;
	Array<class<Weapon> > hitGuns;
	class<Weapon> lastGun;     // The last gun's knock factor (DoomerfallShotgunRates), kept for the next shot.
	double lastFactor;
	// Enemies in flight from a knockback.
	Array<Actor> flyers;
	Array<Actor> flyShooters;
	Array<double> flyLastSpeed;
	Array<double> flySlamSpeed; // How fast it would be going here had the shove been SlamKnock's.
	Array<double> flyStart;     // That speed at the launch.
	Array<double> flyExtra;     // What is left of the extra shove in its velocity (friction takes its share each tic).
	Array<double> flyDirX;      // The launch direction.
	Array<double> flyDirY;
	Array<double> flyX;
	Array<double> flyY;
	Array<int> flyTics;

	override void WorldThingDamaged(WorldEvent e)
	{
		let victim = e.Thing;
		let src = e.DamageSource;
		if (e.Damage <= 0 || !victim || victim.player || !src || !src.player || src.player.mo != src) return;
		if (Rule(ShotKnockBp) <= 0) return;
		class<Weapon> gun;
		int skill;
		DoomerfallShotTag tag;
		if (!DoomerfallShots.Find(src, e.Inflictor, gun, skill, tag) || skill != SkillShotguns) return;
		int i = hitVictims.Find(victim);
		if (i < hitVictims.Size()) { hitPellets[i]++; return; }
		hitVictims.Push(victim);
		hitShooters.Push(src);
		hitPellets.Push(1);
		hitGuns.Push(gun);
	}

	override void WorldTick()
	{
		for (int i = 0; i < hitVictims.Size(); i++) Knock(hitVictims[i], hitShooters[i], hitPellets[i], hitGuns[i]);
		hitVictims.Clear();
		hitShooters.Clear();
		hitPellets.Clear();
		hitGuns.Clear();
		Fly();

		if (!DoomerfallRules.HasCharacter()) return; // Rules come from Daggerfall's character only.
		for (int i = 0; i < MAXPLAYERS; i++)
		{
			let mo = playeringame[i] ? players[i].mo : null;
			if (mo && mo.health > 0 && !mo.FindInventory("DoomerfallShotgunsPerks")) mo.GiveInventory("DoomerfallShotgunsPerks", 1);
		}
	}

	// Strongest launch at the current strength: every pellet on a 100-mass enemy.
	static double FullSpeed()
	{
		return BaseKnock * Rule(ShotKnockBp) / 10000.;
	}

	void Knock(Actor victim, Actor shooter, int pellets, class<Weapon> gun)
	{
		if (!victim || !shooter || victim.health <= 0 || victim.bDontThrust) return;
		double full = FullSpeed();
		if (full <= 0) return;
		double share = min(1., pellets / (RefPellets * (1 + Rule(ShotPelletBp) / 10000.)));
		double size = min(1., sqrt(100. / max(1, victim.Mass)));
		if (gun != lastGun || lastFactor <= 0) { lastGun = gun; lastFactor = DoomerfallShotgunRates.KnockFactor(gun); }
		double speed = full * share * size * lastFactor;
		if (speed < MinSpeed) return;
		int i = flyers.Find(victim);
		// What an earlier shot's extra shove still adds to its speed, and this one's: neither counts for wall damage.
		double residue = i < flyers.Size() ? flyExtra[i] : 0;
		double added = speed * (1 - SlamKnock / BaseKnock);
		Vector2 dir = Actor.AngleToVector(shooter.AngleTo(victim), 1);
		victim.Vel.XY += dir * speed;
		double slamSpeed = max(0., (victim.Vel.XY - dir * added).Length() - residue);
		bool stagger = full * share * size >= StaggerSpeed && // as before the knock factor: the factor sets distance only
!victim.bNoPain && victim.FindState("Pain");
		if (stagger) victim.SetState(victim.FindState("Pain"));
		Log(String.Format("knock %s pellets %d share %.3f size %.3f slow %.3f speed %.2f%s", victim.GetClassName(), pellets, share, size, lastFactor, speed, stagger ? " stagger" : ""));
		if (i == flyers.Size())
		{
			flyers.Push(victim);
			flyShooters.Push(shooter);
			flyLastSpeed.Push(0);
			flySlamSpeed.Push(0);
			flyStart.Push(0);
			flyExtra.Push(0);
			flyDirX.Push(0);
			flyDirY.Push(0);
			flyX.Push(0);
			flyY.Push(0);
			flyTics.Push(0);
		}
		flyShooters[i] = shooter; // A new shot: a new slam and collision are allowed.
		flyLastSpeed[i] = victim.Vel.XY.Length();
		flySlamSpeed[i] = slamSpeed;
		flyStart[i] = slamSpeed;
		flyExtra[i] = residue + added;
		Vector2 heading = victim.Vel.XY.Length() > 0 ? victim.Vel.XY.Unit() : dir;
		flyDirX[i] = heading.X;
		flyDirY[i] = heading.Y;
		flyX[i] = victim.pos.X;
		flyY[i] = victim.pos.Y;
		flyTics[i] = 0;
	}

	// Each tic of a knocked enemy's flight: the movement Doom just ran stopped on a wall (MovementBlockingLine, cleared
	// each tic before the move) or on an actor (its speed suddenly lost) -> slam or collision damage, then done.
	// The damage reads not the real speed but SlamImpact's: what a SlamKnock shove would have hit the same thing with.
	void Fly()
	{
		for (int i = flyers.Size() - 1; i >= 0; i--)
		{
			let mo = flyers[i];
			bool done = !mo || mo.health <= 0 || ++flyTics[i] > FlightTics;
			if (!done)
			{
				double last = flyLastSpeed[i], now = mo.Vel.XY.Length(), full = SlamKnock * Rule(ShotKnockBp) / 10000.;
				if (mo.MovementBlockingLine && now < last * 0.5)
				{
					double strength = full > 0 ? min(1., SlamImpact(i, last) / full) : 0;
					Hit(mo, flyShooters[i], Rule(ShotSlamDamage), strength, "slam");
					done = true;
				}
				else if (mo.BlockingMobj && now < last * 0.5 && mo.BlockingMobj != flyShooters[i] && mo.BlockingMobj.bShootable)
				{
					let other = mo.BlockingMobj;
					double strength = full > 0 ? min(1., SlamImpact(i, last) / full) : 0;
					Hit(mo, flyShooters[i], Rule(ShotCollideDamage), strength, "collide");
					Hit(other, flyShooters[i], Rule(ShotCollideDamage), strength, "collided");
					done = true;
				}
				else if (now < SlamKnock / 16) done = true; // the flight is over
				flyLastSpeed[i] = now;
				if (mo.pos.Z <= mo.floorz) flySlamSpeed[i] = max(0., flySlamSpeed[i] - (1 - Friction) * (mo.pos.XY - (flyX[i], flyY[i])).Length());
				if (flyTics[i] > 1 && mo.pos.Z <= mo.floorz) flyExtra[i] *= Friction; // the launch tic has not moved yet
				flyX[i] = mo.pos.X;
				flyY[i] = mo.pos.Y;
			}
			if (!done) continue;
			flyers.Delete(i);
			flyShooters.Delete(i);
			flyLastSpeed.Delete(i);
			flySlamSpeed.Delete(i);
			flyStart.Delete(i);
			flyExtra.Delete(i);
			flyDirX.Delete(i);
			flyDirY.Delete(i);
			flyX.Delete(i);
			flyY.Delete(i);
			flyTics.Delete(i);
		}
	}

	// The speed a SlamKnock shove would have had on hitting what has just stopped flyer i (0: it would not have got that
	// far). Friction takes speed in proportion to the distance slid (flySlamSpeed); the contact point is up to one
	// tic's move ahead (last), and that slide too moved a tic at a time.
	double SlamImpact(int i, double last)
	{
		let mo = flyers[i];
		Vector2 dir = (flyDirX[i], flyDirY[i]);
		double free = 0, blocked = last + 1;
		for (int n = 0; n < 10; n++)
		{
			double mid = (free + blocked) / 2;
			if (mo.CheckMove(mo.pos.XY + dir * mid, PCM_DROPOFF)) free = mid;
			else blocked = mid;
		}
		double there = flySlamSpeed[i] - (1 - Friction) * ((mo.pos.XY - (flyX[i], flyY[i])).Length() + free);
		if (there <= 0) return 0;
		double v = flyStart[i];
		while (v * Friction >= there) v *= Friction;
		return v >= SlamKnock / 16 ? v : 0;
	}

	static void Hit(Actor mo, Actor shooter, int most, double strength, String what)
	{
		if (!mo || mo.health <= 0 || strength <= 0) return; // strength 0: as before, nothing happens
		int dmg = int(round(most * strength));
		Log(String.Format("%s %s speed share %.3f damage %d (most %d)", what, mo.GetClassName(), strength, dmg, most));
		if (dmg > 0) mo.DamageMobj(null, shooter, dmg, 'None', DMG_THRUSTLESS);
	}
}

// On the player while Daggerfall's character is loaded: the damage bonus, narrower spread, more pellets and faster reloads.
class DoomerfallShotgunsPerks : DoomerfallHitPart
{
	Weapon trackedGun;
	State lastState;
	int lastTics;
	bool reloading, firedSinceReady, readyLastTic;
	double cutCarry;
	int shotTic;
	int lastAmmo;

	Default
	{
		Inventory.MaxAmount 1;
		+INVENTORY.UNDROPPABLE
		+INVENTORY.UNTOSSABLE
		+INVENTORY.UNCLEARABLE
	}

	override void BeginPlay()
	{
		Super.BeginPlay();
		shotTic = -1;
	}

	override int ModifyPellets(Weapon weap, int pellets)
	{
		if (!DoomerfallShotguns.IsShotgun(weap) || pellets <= 0) return pellets;
		shotTic = level.maptime;
		int bp = DoomerfallShotguns.Rule(DoomerfallShotguns.ShotPelletBp);
		if (bp <= 0) return pellets;
		int more = DoomerfallShotguns.Scale(pellets, 1 + bp / 10000.);
		DoomerfallShotguns.Log(String.Format("pellets %s %d -> %d", weap.GetClassName(), pellets, more));
		return more;
	}

	// The spread factor for this shot (StateProvider.DD_Spread asks each item on the player).
	override double ModifySpread(Weapon weap, double factor)
	{
		int bp = DoomerfallShotguns.IsShotgun(weap) ? DoomerfallShotguns.Rule(DoomerfallShotguns.ShotSpreadBp) : 0;
		if (bp <= 0) return factor;
		DoomerfallShotguns.Log(String.Format("spread %s x%.2f", weap.GetClassName(), 1 - bp / 10000.));
		return factor * (1 - bp / 10000.);
	}

	int hitBp;
	Actor hitBy;

	// A pellet of the gun's on another (DoomerfallDamagePool): the skill's damage into the increased pool.
	override void AddHit(DoomerfallDamagePool pool, int damage, Actor inflictor, Actor victim, int flags)
	{
		hitBp = 0;
		if (!owner || !DoomerfallShotguns.FromGun(owner, inflictor)) return;
		hitBp = max(0, DoomerfallShotguns.Rule(DoomerfallShotguns.ShotDamageBp));
		hitBy = inflictor;
		pool.AddIncreased(hitBp);
	}

	override void Dealt(int damage, int dealt, Actor victim)
	{
		if (hitBp <= 0) return;
		DoomerfallShotguns.Log(String.Format("hit %s with %s: %d -> %d", victim ? victim.GetClassName() : 'None', hitBy ? hitBy.GetClassName() : 'None', damage, dealt));
		hitBp = 0;
	}

	// Runs after the player's weapon frames moved this tic, so a frame entered this tic still has all its tics.
	override void DoEffect()
	{
		Super.DoEffect();
		let p = owner ? owner.player : null;
		let w = p ? p.ReadyWeapon : null;
		let psp = p ? p.FindPSprite(PSP_WEAPON) : null;
		int cut = DoomerfallShotguns.Rule(DoomerfallShotguns.ShotReloadBp);
		if (!psp || cut <= 0 || !DoomerfallShotguns.IsShotgun(w) || p.PendingWeapon != WP_NOCHANGE || w != trackedGun)
		{
			trackedGun = (psp && DoomerfallShotguns.IsShotgun(w) && p.PendingWeapon == WP_NOCHANGE) ? w : null;
			reloading = false;
			readyLastTic = p && (p.WeaponState & WF_WEAPONREADY);
			lastState = psp ? psp.CurState : null;
			lastTics = psp ? psp.Tics : 0;
			lastAmmo = AmmoNow(w);
			return;
		}

		int ammo = AmmoNow(w);
		bool shot = shotTic == level.maptime || (ammo < lastAmmo && (p.cmd.buttons & (BT_ATTACK | BT_ALTATTACK)));
		lastAmmo = ammo;
		bool entered = psp.CurState != lastState || psp.Tics > lastTics;
		bool hasReload = w.FindState("Reload") != null;
		bool magEmpty = w.AmmoType1 && w.AmmoType2 && owner.CountInv(w.AmmoType1) < w.AmmoUse1;
		bool wasReady = readyLastTic;
		readyLastTic = p.WeaponState & WF_WEAPONREADY;
		if (p.WeaponState & WF_WEAPONREADY)
		{
			reloading = false;
			firedSinceReady = false;
		}
		else if (shot)
		{
			// The frames after a shot: a stock gun's pump or reload, or DRLA's autoreload when the magazine ran dry.
			let autoOption = CVar.GetCVar("DRLA_autoreload", p);
			reloading = !hasReload || (magEmpty && autoOption && autoOption.GetBool());
			firedSinceReady = true;
			entered = false; // Not the frame that fired.
			cutCarry = 0;
		}
		else if (entered && (psp.CurState == w.FindState("Fire") || psp.CurState == w.FindState("Hold")))
			reloading = false; // Firing again (a stock gun's A_ReFire): the next shot's frames are not a reload.
		// A reload starts only as the gun leaves its ready state without firing: the reload key (A_WeaponReady's reload)
		// or a pull on an empty magazine (DRLA's Fire goes to Reload). Holding the key later changes nothing.
		else if (!reloading && wasReady && hasReload && ((p.cmd.buttons & BT_RELOAD) || magEmpty))
		{
			reloading = true;
			cutCarry = 0;
		}

		if (reloading && entered && psp.Tics > 1)
		{
			int before = psp.Tics;
			cutCarry += before * cut / 10000.;
			int remove = min(int(cutCarry), before - 1);
			cutCarry -= remove;
			psp.Tics -= remove;
			DoomerfallShotguns.Log(String.Format("reload %s frame %d -> %d tics", w.GetClassName(), before, psp.Tics));
		}
		lastState = psp.CurState;
		lastTics = psp.Tics;
	}

	int AmmoNow(Weapon w)
	{
		return (w && w.AmmoType1) ? owner.CountInv(w.AmmoType1) : 0;
	}
}
