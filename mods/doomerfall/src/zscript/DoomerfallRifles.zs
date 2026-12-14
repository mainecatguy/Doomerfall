// The Rifles skill in Doom (work/backlog/skills-in-doom.md, Rifles; owner, 2026-11-26 and 2026-11-28). It applies to hits
// from a gun whose skill is Rifles (DoomerfallWeaponCategory.SkillSlotOf: the guns DoomerfallRifleTag marks). The numbers
// are DoomerfallRules' Rifle* rules; without a Daggerfall character every rule reads off.
//
// The +30 and the pool's bonus are per shot per enemy: a gun whose shot is several bullets in one tic (DRLA's
// Anti-Materiel Rifle: six of 100) gets them once on each enemy it hits. A rail that already passes through enemies (DRLA's
// Gauss Rifle) gets no penetration line of ours, so nothing is hit twice.
//
//   damage bonus   +0% to +60% by skill.
//   25             +30 flat per hit, before every percentage; reloads take 20% less time; hits cripple: each adds its
//                  damage / the enemy's max HP, up to 75%, for as long as the enemy lives. A cripple pool adds another
//                  +10% to the next hit, then refills 2 s later. A crippled enemy moves and attacks that much slower.
//   50             reloads 40% less time; +1 penetration; bonus damage pool: refills over 2 s, each shot spends it. A full
//                  pool gives +100 flat and +100% of the hit, together at most +500; a part-full one that share of all
//                  three. A shot with several hits shares one flat amount and one limit.
//   75             a crippled enemy takes 2% more damage per 1% cripple, from any source.
//   100            the shot passes through every enemy on its line: the first beyond the one hit takes full damage, each
//                  after that 3/4 of the one before.
//
// Order of one hit: the player's DamageMultiply and Daggerfall damage bonus, then DoomerfallDamagePool (the +30 as the
// shot's own damage, the skill's +x% in the increased pool with the player's other increased bonuses), then on the enemy
// DoomerfallCripple (pool bonus, which the player's bonuses therefore never raise, then the 75 bonus; both "more", owner
// 2026-11-28).
class DoomerfallRifles : StaticEventHandler
{
	const RiflesSkill = DoomerfallWeaponCategory.RiflesSlot;
	const MaxSteps = 256;    // safety stop for one penetration line
	const PenRange = 8192.;  // as far as a hitscan bullet

	clearscope static int Rule(int index)
	{
		return DoomerfallRules.Get(index);
	}

	clearscope static bool IsRifle(Weapon w)
	{
		return w && DoomerfallWeaponCategory.SkillSlotOf(w) == RiflesSkill;
	}

	// x, rounding the fraction up with its chance.
	static int Round(double x)
	{
		int whole = int(x);
		if (frandom[DoomerfallRifles](0, 1) < x - whole) whole++;
		return max(1, whole);
	}

	// Perk log lines: always in the log, capped unless dd_perklog is on (tests).
	int logged;
	static void Log(String msg)
	{
		let h = DoomerfallRifles(StaticEventHandler.Find("DoomerfallRifles"));
		let all = CVar.FindCVar("dd_perklog");
		if (!h || (h.logged >= 200 && !(all && all.GetBool()))) return;
		h.logged++;
		DDLog.Debug(String.Format("rifles: %s", msg));
	}

	static DoomerfallRiflesPerks PerksOf(Actor a)
	{
		return a && a.player && a.player.mo == a ? DoomerfallRiflesPerks(a.FindInventory("DoomerfallRiflesPerks")) : null;
	}

	// Penetration lines waiting for the next tick.
	Array<Actor> qFrom, qShooter;
	Array<double> qX, qY, qZ, qDX, qDY;
	Array<int> qDamage;
	Array<Name> qType;
	bool penetrating; // while this handler deals a penetration hit
	int piercingRailTic; // level.maptime of the last rifle rail that passes through enemies by itself

	void ClearQueue()
	{
		qFrom.Clear(); qShooter.Clear(); qX.Clear(); qY.Clear(); qZ.Clear(); qDX.Clear(); qDY.Clear();
		qDamage.Clear(); qType.Clear();
	}

	override void WorldUnloaded(WorldEvent e)
	{
		ClearQueue();
	}

	override void WorldTick()
	{
		for (int i = 0; i < qFrom.Size(); i++)
		{
			let shooter = qShooter[i];
			if (shooter && shooter.health > 0) Penetrate(qFrom[i], shooter, (qX[i], qY[i], qZ[i]), (qDX[i], qDY[i], 0), qDamage[i], qType[i]);
		}
		ClearQueue();

		if (!DoomerfallRules.HasCharacter()) return; // Rules come from Daggerfall's character only.
		for (int i = 0; i < MAXPLAYERS; i++)
		{
			let mo = playeringame[i] ? players[i].mo : null;
			if (!mo || mo.health <= 0) continue;
			if (!mo.FindInventory("DoomerfallRiflesPerks")) mo.GiveInventory("DoomerfallRiflesPerks", 1);
		}
	}

	// A rifle bullet spends the bonus pool when fired, hit or miss. Never stops the bullet.
	override bool WorldHitscanPreFired(WorldEvent e)
	{
		let mo = e.Thing;
		if (!mo || e.Damage <= 0 || (e.AttackLineFlags & LAF_NOINTERACT)) return false;
		let perks = PerksOf(mo);
		if (perks && IsRifle(mo.player.ReadyWeapon)) perks.Shot(level.maptime);
		return false;
	}

	// The same for a rail, and note one that pierces by itself (A_RailAttack without RGF_NOPIERCING).
	override bool WorldRailgunPreFired(WorldEvent e)
	{
		let mo = e.Thing;
		let perks = PerksOf(mo);
		if (!perks || !IsRifle(mo.player.ReadyWeapon) || e.RailParams.damage <= 0) return false;
		perks.Shot(level.maptime);
		if (!(e.RailParams.flags & RGF_NOPIERCING) && e.RailParams.limit != 1) piercingRailTic = level.maptime;
		return false;
	}

	// The same for a projectile a rifle fires.
	override void WorldThingSpawned(WorldEvent e)
	{
		let m = e.Thing;
		if (!m || !(m.bMissile || m.default.bMissile) || penetrating) return;
		let perks = PerksOf(m.target);
		if (!perks) return;
		let tag = DoomerfallShots.Tag(m);
		if (tag && tag.skill == RiflesSkill && tag.generation == 0 && tag.fireTic == level.maptime) perks.Shot(level.maptime);
	}

	// After the hit: cripple, and a direct hit goes on through.
	override void WorldThingDamaged(WorldEvent e)
	{
		let victim = e.Thing;
		let src = e.DamageSource;
		if (e.Damage <= 0 || !victim || victim.player) return;
		let perks = PerksOf(src);
		if (!perks) return;
		class<Weapon> gun;
		int skill;
		DoomerfallShotTag tag;
		if (!penetrating && (!DoomerfallShots.Find(src, e.Inflictor, gun, skill, tag) || skill != RiflesSkill)) return;

		if (victim.health > 0 && victim.bIsMonster) Cripple(victim, perks, e.Damage);

		if (penetrating || (e.DamageFlags & DMG_EXPLOSION)) return;
		if (piercingRailTic == level.maptime && e.Inflictor && e.Inflictor.bIsPuff) return;
		if (Rule(DoomerfallRules.RiflePen) <= 0 && Rule(DoomerfallRules.RifleOverpenBp) <= 0) return;
		// The bullet's line, as Automatics takes it: a projectile's flight, or the shooter's eye to the puff; level.
		Vector3 at = victim.pos + (0, 0, victim.height / 2);
		Vector3 dir;
		let inf = e.Inflictor;
		Vector3 eye = src.pos + (0, 0, src.player.viewz - src.pos.z);
		if (inf && !inf.bIsPuff && inf.Vel.Length() > 0) dir = inf.Vel;
		else if (inf && inf.bIsPuff) dir = inf.pos - eye;
		else dir = at - eye;
		if (inf) at.Z = clamp(inf.pos.Z, victim.pos.Z, victim.pos.Z + victim.height);
		if (dir.XY.Length() <= 0) return;
		Vector2 d = dir.XY.Unit();
		qFrom.Push(victim); qShooter.Push(src);
		qX.Push(at.X); qY.Push(at.Y); qZ.Push(at.Z); qDX.Push(d.X); qDY.Push(d.Y);
		qDamage.Push(perks.Carried(victim, e.Damage));
		qType.Push(e.DamageType);
	}

	static void Cripple(Actor victim, DoomerfallRiflesPerks perks, int damage)
	{
		int most = Rule(DoomerfallRules.RifleCrippleMaxBp);
		if (most <= 0) return;
		let c = DoomerfallCripple.Ensure(victim);
		if (!c) return;
		// Max HP as the hit lands: the spawn health, or more if something gave this enemy more.
		double maxHp = max(1, max(victim.GetSpawnHealth(), victim.health + damage));
		double add = damage / maxHp;
		double pool = 0;
		if (perks.PoolReady())
		{
			pool = Rule(DoomerfallRules.RifleCripplePoolBp) / 10000.;
			if (c.amountCripple >= most / 10000.) pool = 0; // nothing to add: keep it
			else if (pool > 0) perks.cripplePoolTic = level.maptime;
		}
		double before = c.amountCripple;
		c.amountCripple = max(before, min(before + add + pool, most / 10000.));
		if (c.amountCripple != before) Log(String.Format("cripple %s %.4f -> %.4f (hit %d of %.0f, pool %.2f) tic %d",
			victim.GetClassName(), before, c.amountCripple, damage, maxHp, pool, level.maptime));
	}

	// The shot goes on along its line: 1 more enemy at 50; at 100 every enemy, each after the first of them taking less.
	void Penetrate(Actor from, Actor shooter, Vector3 at, Vector3 dir, int damage, Name type)
	{
		int falloff = Rule(DoomerfallRules.RifleOverpenBp);
		int limit = falloff > 0 ? MaxSteps : Rule(DoomerfallRules.RiflePen);
		let tracer = new("DoomerfallRiflesTracer");
		tracer.shooter = shooter;
		tracer.done.Push(from);
		double carried = damage;
		for (int k = 1; k <= limit; k++)
		{
			if (k > 1 && falloff > 0) carried *= falloff / 10000.;
			bool hit = tracer.Trace(at, level.PointInSector(at.XY), dir, PenRange, 0, Line.ML_BLOCKEVERYTHING | Line.ML_BLOCKHITSCAN);
			Vector3 hitPos = hit ? tracer.Results.HitPos : at + dir * PenRange;
			Actor next = hit && tracer.Results.HitType == TRACE_HitActor ? tracer.Results.HitActor : null;
			if (!next)
			{
				if (hit) Actor.Spawn("BulletPuff", hitPos);
				return;
			}
			tracer.done.Push(next);
			int dealt = max(1, int(round(carried)));
			Log(String.Format("penetrate %d -> %s damage %d tic %d", k, next.GetClassName(), dealt, level.maptime));
			if (!next.bNoBlood) next.SpawnBlood(hitPos, atan2(-dir.Y, -dir.X), dealt);
			penetrating = true;
			// Already carries the player's bonuses: none apply again.
			next.DamageMobj(null, shooter, dealt, type, DMG_THRUSTLESS | DMG_NO_ENHANCE | DMG_DD_DEALT);
			penetrating = false;
		}
	}
}

// A penetration line: stops at walls and at the next live shootable thing it has not hit yet.
class DoomerfallRiflesTracer : LineTracer
{
	Actor shooter;
	Array<Actor> done;

	override ETraceStatus TraceCallback()
	{
		if (Results.HitType == TRACE_HitActor)
		{
			let a = Results.HitActor;
			if (a == shooter || a.player || !a.bShootable || a.health <= 0 || done.Find(a) < done.Size()) return TRACE_Skip;
		}
		return TRACE_Stop;
	}
}

// On the player while Daggerfall's character is loaded: the damage bonus, the +30, the shots' bonus pool, faster reloads.
class DoomerfallRiflesPerks : DoomerfallHitPart
{
	const Kept = 32; // shots remembered, for projectiles still in flight

	// The bonus pool, one entry per shot (a tic in which the rifle fired).
	Array<int> shotTics;
	Array<double> shotShare; // how much of the pool it spent
	int lastShotTic;
	int cripplePoolTic;

	// The last hit's damage before the enemy's 75 bonus (penetration carries it on).
	Actor hitVictim;
	int hitDamage, hitTic;

	Weapon trackedGun;
	State lastState;
	int lastTics, lastAmmo;
	bool reloading, readyLastTic;
	double cutCarry;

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
		ResetClocks();
	}

	// The item travels with the player, but level.maptime starts again on each map, so the tics kept here mean nothing
	// there. Both pools start the new map full.
	override void Travelled()
	{
		Super.Travelled();
		ResetClocks();
	}

	void ResetClocks()
	{
		lastShotTic = cripplePoolTic = -100000;
		shotTics.Clear();
		shotShare.Clear();
		hitVictim = null;
		hitTic = -1;
	}

	// The shot fired at this tic, spending the pool if it is new: what has refilled since the last shot.
	int Shot(int tic)
	{
		int i = shotTics.Find(tic);
		if (i < shotTics.Size()) return i;
		int ms = DoomerfallRifles.Rule(DoomerfallRules.RiflePoolRefillMs);
		double share = ms > 0 ? clamp((tic - lastShotTic) * 1000. / (ms * TICRATE), 0., 1.) : 0;
		lastShotTic = tic;
		if (shotTics.Size() >= Kept)
		{
			shotTics.Delete(0); shotShare.Delete(0);
		}
		shotTics.Push(tic);
		shotShare.Push(share);
		if (share > 0 && DoomerfallRifles.Rule(DoomerfallRules.RiflePoolCap) > 0)
			DoomerfallRifles.Log(String.Format("shot pool %.3f tic %d", share, tic));
		return shotTics.Size() - 1;
	}

	double ShareOf(int tic)
	{
		int i = shotTics.Find(tic);
		return i < shotTics.Size() ? shotShare[i] : 0;
	}

	bool PoolReady()
	{
		int ms = DoomerfallRifles.Rule(DoomerfallRules.RifleCripplePoolMs);
		return ms > 0 && level.maptime - cripplePoolTic >= ms * TICRATE / 1000;
	}

	int Carried(Actor victim, int dealt)
	{
		return victim == hitVictim && hitTic == level.maptime ? hitDamage : dealt;
	}

	class<Weapon> hitGun;
	double hitFlat;
	int hitBp;
	bool hitting;

	// A hit of a Rifles gun's on another (DoomerfallDamagePool): the +30 once per shot on each enemy as the shot's own
	// damage (raised by the engine's factors), the skill's damage into the increased pool.
	override void AddHit(DoomerfallDamagePool pool, int damage, Actor inflictor, Actor source, int flags)
	{
		hitting = false;
		if (!owner || !owner.player || !source) return;
		class<Weapon> gun;
		int skill;
		DoomerfallShotTag tag;
		if (!DoomerfallShots.Find(owner, inflictor, gun, skill, tag) || skill != DoomerfallRifles.RiflesSkill) return;
		// DamageMultiply and Daggerfall's damage bonus came before this, so the flat damage is raised by them here.
		double early = owner.DamageMultiply * (1 + DoomerfallShots.BonusBp(inflictor) / 10000.);
		int fired = tag ? tag.fireTic : level.maptime;
		let c = DoomerfallCripple.Ensure(source);
		double flat = 0;
		if (c && c.flatShot != fired) // once per shot on each enemy
		{
			c.flatShot = fired;
			flat = DoomerfallRifles.Rule(DoomerfallRules.RifleFlat) * early;
		}
		hitting = true;
		hitGun = gun;
		hitFlat = flat;
		hitBp = DoomerfallRifles.Rule(DoomerfallRules.RifleDamageBp);
		pool.AddFlat(flat);
		pool.AddIncreased(hitBp);

		// The pool's bonus is added on the enemy, after all of the player's multipliers.
		if (fired == level.maptime) Shot(fired);
		if (!c) return;
		c.pending = self;
		c.pendingTic = level.maptime;
		c.pendingShot = fired;
	}

	// The log line; the x is this skill's own increased part.
	override void Dealt(int damage, int dealt, Actor victim)
	{
		if (!hitting) return;
		hitting = false;
		DoomerfallRifles.Log(String.Format("hit %s with %s: %d -> %d (flat %.1f x%.4f) tic %d", victim ? victim.GetClassName() : 'None', hitGun.GetClassName(),
			damage, dealt, hitFlat, 1 + hitBp / 10000., level.maptime));
	}

	// Faster reloads, as Pistols does them. Runs after the player's weapon frames moved this tic.
	override void DoEffect()
	{
		Super.DoEffect();
		let p = owner ? owner.player : null;
		let w = p ? p.ReadyWeapon : null;
		let psp = p ? p.FindPSprite(PSP_WEAPON) : null;
		int cut = DoomerfallRifles.Rule(DoomerfallRules.RifleReloadBp);
		bool usable = psp && cut > 0 && DoomerfallRifles.IsRifle(w) && w.FindState("Reload") != null && p.PendingWeapon == WP_NOCHANGE;
		if (!usable || w != trackedGun)
		{
			trackedGun = usable ? w : null;
			reloading = false;
			readyLastTic = p && (p.WeaponState & WF_WEAPONREADY);
			lastState = psp ? psp.CurState : null;
			lastTics = psp ? psp.Tics : 0;
			lastAmmo = AmmoNow(w);
			return;
		}

		int ammo = AmmoNow(w);
		bool shot = ammo < lastAmmo;
		lastAmmo = ammo;
		bool entered = psp.CurState != lastState || psp.Tics > lastTics;
		bool magEmpty = w.AmmoType1 && w.AmmoType2 && owner.CountInv(w.AmmoType1) < w.AmmoUse1;
		bool wasReady = readyLastTic;
		readyLastTic = p.WeaponState & WF_WEAPONREADY;
		if (p.WeaponState & WF_WEAPONREADY) reloading = false;
		else if (shot)
		{
			// The frames after a shot are a reload only when DRLA's autoreload takes over after the magazine ran dry.
			let autoOption = CVar.GetCVar("DRLA_autoreload", p);
			reloading = magEmpty && autoOption && autoOption.GetBool();
			entered = false; // Not the frame that fired.
			cutCarry = 0;
		}
		else if (entered && (psp.CurState == w.FindState("Fire") || psp.CurState == w.FindState("Hold")))
			reloading = false;
		// A reload starts only as the gun leaves its ready state without firing: the reload key or a pull on an empty magazine.
		else if (!reloading && wasReady && ((p.cmd.buttons & BT_RELOAD) || magEmpty))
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
			DoomerfallRifles.Log(String.Format("reload %s frame %d -> %d tics", w.GetClassName(), before, psp.Tics));
		}
		lastState = psp.CurState;
		lastTics = psp.Tics;
	}

	int AmmoNow(Weapon w)
	{
		return (w && w.AmmoType1) ? owner.CountInv(w.AmmoType1) : 0;
	}
}

// Rides on an enemy a rifle has hit, until it dies. Holds its cripple; adds the shot's pool bonus and the 75 bonus to the
// damage it takes; and slows it by holding its current frame back for that share of the tics, so it walks (A_Chase runs
// once per frame) and attacks that much slower. Pain frames are left alone. Doom only; Doom's saves keep it.
class DoomerfallCripple : Inventory
{
	double amountCripple;  // 0 to 0.75
	double held;           // tics owed
	DoomerfallRiflesPerks pending; // the rifle hit being dealt now
	int pendingTic, pendingShot;
	int flatShot, poolShot;        // the shot (its tic) that last added its +30, and its pool bonus
	double poolFlat, poolLimit;    // what is left of that shot's flat and total pool bonus on this enemy

	override void BeginPlay()
	{
		Super.BeginPlay();
		flatShot = poolShot = -1;
	}

	// The pool's bonus for a hit of this much damage from that shot.
	int PoolBonus(DoomerfallRiflesPerks perks, int shot, int damage)
	{
		double share = perks.ShareOf(shot);
		if (poolShot != shot)
		{
			poolShot = shot;
			poolFlat = share * DoomerfallRifles.Rule(DoomerfallRules.RiflePoolFlat);
			poolLimit = share * DoomerfallRifles.Rule(DoomerfallRules.RiflePoolCap);
		}
		double flat = min(poolFlat, poolLimit);
		double part = min(damage * share * DoomerfallRifles.Rule(DoomerfallRules.RiflePoolBp) / 10000., poolLimit - flat);
		poolFlat -= flat;
		poolLimit -= flat + part;
		return int(round(flat + part));
	}

	Default
	{
		Inventory.MaxAmount 1;
		+INVENTORY.UNDROPPABLE
		+INVENTORY.UNTOSSABLE
		+INVENTORY.UNCLEARABLE
	}

	// The enemy's item, first in its inventory so it sees the damage before the enemy's other modifiers.
	static DoomerfallCripple Ensure(Actor a)
	{
		let c = DoomerfallCripple(a.FindInventory("DoomerfallCripple"));
		if (!c)
		{
			a.GiveInventory("DoomerfallCripple", 1);
			return DoomerfallCripple(a.FindInventory("DoomerfallCripple"));
		}
		if (a.Inv != c)
		{
			a.RemoveInventory(c);
			a.AddInventory(c);
		}
		return c;
	}

	override void ModifyDamage(int damage, Name damageType, out int newdamage, bool passive, Actor inflictor, Actor source, int flags)
	{
		if (!passive || damage <= 0) return;
		int total = damage;
		if (pending && pendingTic == level.maptime && source == pending.owner)
		{
			int bonus = PoolBonus(pending, pendingShot, damage);
			total += bonus;
			pending.hitVictim = owner;
			pending.hitDamage = total;
			pending.hitTic = level.maptime;
			if (bonus > 0) DoomerfallRifles.Log(String.Format("pool %s %d -> %d (+%d) tic %d", owner.GetClassName(), damage, total, bonus, level.maptime));
		}
		pending = null;
		int taken = DoomerfallRifles.Rule(DoomerfallRules.RifleCrippleTakenBp);
		if (taken > 0 && amountCripple > 0)
		{
			int raised = DoomerfallRifles.Round(total * (1 + amountCripple * taken / 10000.));
			DoomerfallRifles.Log(String.Format("crippled %s takes %d -> %d (cripple %.4f) from %s tic %d", owner.GetClassName(), total, raised,
				amountCripple, inflictor ? inflictor.GetClassName() : 'None', level.maptime));
			total = raised;
		}
		if (total != damage) newdamage = total;
	}

	override void DoEffect()
	{
		Super.DoEffect();
		if (!owner || owner.health <= 0)
		{
			Destroy(); // a resurrected monster starts whole
			return;
		}
		if (amountCripple <= 0 || owner.tics <= 0) return;
		let pain = owner.FindState("Pain");
		if (pain && owner.InStateSequence(owner.CurState, pain)) return;
		held += amountCripple;
		if (held >= 1)
		{
			held -= 1;
			owner.tics++;
		}
	}
}
