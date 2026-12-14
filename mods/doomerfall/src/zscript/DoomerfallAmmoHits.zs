// What the loaded ammo does when its bullet or pellet hits (card ammotypes/04, owner 2026-12-14): one shared version of
// each effect, used by shells and bullets alike. Part of the ammo and material code (DoomerfallAmmoShots.zs). An ammo's
// effect class says which of these it has (DoomerfallAmmoEffect.Pierce, BleedShare, BurnShare, Fragments).
//
//   Pierce      the bullet passes into this many more enemies on its line, each taking the hit's full damage. It adds to
//               the skills' penetration (Automatics 50 bands, Rifles 50): the skill's line hits the next enemies as
//               before, and the ammo's own hit goes to the enemy after those. At Rifles 100 every enemy on the line is
//               already hit, so the ammo adds nothing there.
//   Burn        the enemy burns for this share of the hit's damage, over 3 s, stacking without limit: the game's burn
//               (DoomerfallBurn.zs), the same one Energy Weapons sets, so plasma at Energy Weapons 50+ sets it off.
//   Bleed       the enemy bleeds for this share of the hit's damage, over 3 s, stacking without limit (DoomerfallBleed
//               below). Every enemy bleeds for now (bloodless enemies are ammotypes/10).
//   Fragments   the hit bursts into fragments behind the enemy, the same as Pistols 100's (DoomerfallPistols.Burst): a
//               30-degree V, each fragment a share of the hit's damage, locking on within 2.5 degrees. With Pistols 100 on
//               a pistol hit the two add up: one V of both counts.
//
// "The hit's damage" is what the hit dealt after the player's bonuses (Daggerfall's damage bonus, skills, attributes),
// before the enemy's own modifiers, as the skills' penetration carries it (DoomerfallAmmoHitRecord). Burn and bleed are
// on every hit of the bullet: the first enemy and every enemy it passes into, by the ammo or by a skill (a pistol's
// carry-through too). Fragments and the ammo's own pierce start only from the first enemy.
//
// Only hits the shot hook made carry these effects: a bullet or pellet (its puff) of the held gun in a tic in which a
// hitscan shot of it went through the hook (DoomerfallAmmoBullet.MarkHitscan). Projectile and rail guns do not fire as
// the ammo and keep the tier's old bonus instead (DoomerfallPowderPause.AddHit, Unreached), with no effect.
class DoomerfallAmmoHits : StaticEventHandler
{
	const PenRange = 8192.;       // as far as a hitscan bullet
	const MaxSteps = 4096;        // safety stop for one tick's pierce hits
	const FragmentBp = 3333;      // a third of the hit's damage (card)
	const FragmentTurnCdeg = 250; // Pistols 100's lock-on

	// Pierce hits waiting for the next tick: each already knows the enemy it hits (chosen as the hit landed, while the
	// enemies the skills' lines will hit first are still alive to be counted).
	Array<Actor> qVictim, qShooter;
	Array<double> qX, qY, qZ, qDX, qDY;
	Array<int> qDamage;
	Array<Name> qType;
	Array<DoomerfallAmmoEffect> qFx;
	DoomerfallAmmoEffect dealingFx; // while this handler deals a pierce hit, and its damage
	int dealingDamage;
	DoomerfallRiflesTracer tracer;

	static DoomerfallAmmoHits Get()
	{
		return DoomerfallAmmoHits(StaticEventHandler.Find("DoomerfallAmmoHits"));
	}

	static void Log(String msg)
	{
		let all = CVar.FindCVar("dd_perklog");
		if (all && all.GetBool()) DDLog.Debug(String.Format("ammo hits: %s", msg));
	}

	// The loaded ammo's effect behind this hit, when the shot hook made it, or null.
	static DoomerfallAmmoEffect HitBy(Actor src, Actor inflictor)
	{
		if (!src || !src.player || src.player.mo != src || !inflictor || !inflictor.bIsPuff) return null;
		let r = DoomerfallPowderPause(src.FindInventory("DoomerfallPowderPause"));
		if (!r || r.hookTic != level.maptime) return null;
		return DoomerfallAmmoShots.Active(src.player.ReadyWeapon);
	}

	// A further hit of a bullet the ammo made, dealt by a skill (Automatics' or Rifles' penetration, a pistol's
	// carry-through): it gets the burn and bleed of the ammo whose hit started it (this tic or the last).
	static DoomerfallAmmoEffect SkillHitBy(Actor src)
	{
		if (!src || !src.player || src.player.mo != src) return null;
		let a = DoomerfallAutomatics(StaticEventHandler.Find("DoomerfallAutomatics"));
		let f = DoomerfallRifles(StaticEventHandler.Find("DoomerfallRifles"));
		let p = DoomerfallPistols(StaticEventHandler.Find("DoomerfallPistols"));
		if (!(a && a.penetrating) && !(f && f.penetrating) && !(p && p.dealing == DoomerfallPistols.DealCarry)) return null;
		let r = DoomerfallAmmoHitRecord(src.FindInventory("DoomerfallAmmoHitRecord"));
		return r && r.effect && level.maptime - r.effectTic <= 1 ? r.effect : null;
	}

	// How many enemies a skill's own line passes into after a hit of the held gun (-1: every one, Rifles 100).
	static int SkillPierce(Actor src)
	{
		let w = src.player.ReadyWeapon;
		if (DoomerfallAutomatics.IsAutomatic(w) && src.FindInventory("DoomerfallAutomaticsPerks"))
		{
			int pen;
			DoomerfallAutomatics.BandDamage(DoomerfallAutomaticBands.BandOfGun(src, w.GetClass()), pen);
			return pen;
		}
		if (DoomerfallRifles.IsRifle(w) && DoomerfallRifles.PerksOf(src))
		{
			if (DoomerfallRules.Get(DoomerfallRules.RifleOverpenBp) > 0) return -1;
			return DoomerfallRules.Get(DoomerfallRules.RiflePen);
		}
		return 0;
	}

	override void WorldThingDamaged(WorldEvent e)
	{
		let victim = e.Thing;
		let src = e.DamageSource;
		if (e.Damage <= 0 || !victim || victim.player || !src) return;
		bool direct = false;
		let fx = dealingFx;
		if (!fx) { fx = HitBy(src, e.Inflictor); direct = fx != null; }
		if (!fx) fx = SkillHitBy(src);
		if (!fx) return;

		let rec = DoomerfallAmmoHitRecord(src.FindInventory("DoomerfallAmmoHitRecord"));
		// A pierce hit carries the damage it was given; a skill's further hit, what reached the enemy.
		int hit = dealingFx ? dealingDamage : !direct ? e.Damage : rec ? rec.Carried(victim, e.Damage) : e.Damage;
		if (direct && rec) { rec.effect = fx; rec.effectTic = level.maptime; }
		double burn = hit * fx.BurnShare(), bleed = hit * fx.BleedShare();
		if (burn > 0) DoomerfallBurn.Apply(victim, burn, src);
		if (bleed > 0) DoomerfallBleed.Apply(victim, bleed, src);
		Log(String.Format("%s hit %s %d (dealt %d)%s burn %.2f bleed %.2f tic %d", fx.GetClassName(), victim.GetClassName(), hit,
			e.Damage, direct ? "" : " further", burn, bleed, level.maptime));
		if (!direct || (e.DamageFlags & DMG_EXPLOSION)) return;

		if (fx.Fragments() > 0) DoomerfallPistols.AddFragments(victim, src, e.Inflictor, hit, e.DamageType, fx.Fragments(), FragmentBp, FragmentTurnCdeg);
		if (fx.Pierce() > 0) QueuePierce(victim, src, e.Inflictor, hit, e.DamageType, fx);
	}

	// Picks the enemies the ammo passes into: along the shot's line, level (as the skills' lines go), past the ones the
	// skill's own line will hit.
	void QueuePierce(Actor victim, Actor src, Actor inf, int damage, Name type, DoomerfallAmmoEffect fx)
	{
		int skip = SkillPierce(src);
		if (skip < 0) return;
		Vector3 at = victim.pos + (0, 0, victim.height / 2);
		Vector3 eye = src.pos + (0, 0, src.player.viewz - src.pos.z);
		Vector3 dir = inf.pos - eye;
		at.Z = clamp(inf.pos.Z, victim.pos.Z, victim.pos.Z + victim.height);
		if (dir.XY.Length() <= 0) return;
		Vector3 d = (dir.XY.Unit(), 0);
		if (!tracer) tracer = new("DoomerfallRiflesTracer");
		tracer.shooter = src;
		tracer.done.Clear();
		tracer.done.Push(victim);
		for (int k = 0; k < skip + fx.Pierce(); k++)
		{
			bool hit = tracer.Trace(at, level.PointInSector(at.XY), d, PenRange, 0, Line.ML_BLOCKEVERYTHING | Line.ML_BLOCKHITSCAN);
			Actor next = hit && tracer.Results.HitType == TRACE_HitActor ? tracer.Results.HitActor : null;
			Vector3 hitPos = hit ? tracer.Results.HitPos : at + d * PenRange;
			if (!next)
			{
				if (hit && k >= skip) Actor.Spawn("BulletPuff", hitPos);
				return;
			}
			tracer.done.Push(next);
			if (k < skip) continue;
			qVictim.Push(next); qShooter.Push(src); qX.Push(hitPos.X); qY.Push(hitPos.Y); qZ.Push(hitPos.Z);
			qDX.Push(d.X); qDY.Push(d.Y); qDamage.Push(damage); qType.Push(type); qFx.Push(fx);
		}
	}

	override void WorldTick()
	{
		for (int i = 0; i < qVictim.Size() && i < MaxSteps; i++)
		{
			let next = qVictim[i], shooter = qShooter[i];
			if (!next || next.health <= 0 || !shooter || shooter.health <= 0) continue;
			Log(String.Format("%s passes into %s damage %d tic %d", qFx[i].GetClassName(), next.GetClassName(), qDamage[i], level.maptime));
			if (!next.bNoBlood) next.SpawnBlood((qX[i], qY[i], qZ[i]), atan2(-qDY[i], -qDX[i]), qDamage[i]);
			dealingFx = qFx[i];
			dealingDamage = qDamage[i];
			// Already carries the player's bonuses: none apply again.
			next.DamageMobj(null, shooter, qDamage[i], qType[i], DMG_THRUSTLESS | DMG_NO_ENHANCE | DMG_DD_DEALT);
			dealingFx = null;
		}
		Clear();
	}

	override void WorldUnloaded(WorldEvent e)
	{
		Clear();
	}

	void Clear()
	{
		qVictim.Clear(); qShooter.Clear(); qX.Clear(); qY.Clear(); qZ.Clear(); qDX.Clear(); qDY.Clear();
		qDamage.Clear(); qType.Clear(); qFx.Clear();
	}
}

// On the player with the shot item (DoomerfallAmmoShots.WorldTick): the last hit's damage after the player's bonuses
// (the damage pool's result), and the effect of the last hit the ammo made, for the skills' further hits.
class DoomerfallAmmoHitRecord : DoomerfallHitPart
{
	Actor hitVictim;
	int hitDamage, hitTic;
	DoomerfallAmmoEffect effect;
	int effectTic;

	Default
	{
		Inventory.MaxAmount 1;
		+INVENTORY.UNDROPPABLE
		+INVENTORY.UNTOSSABLE
		+INVENTORY.UNCLEARABLE
	}

	override void Dealt(int damage, int dealt, Actor victim)
	{
		hitVictim = victim;
		hitDamage = dealt;
		hitTic = level.maptime;
	}

	// What a hit on this victim dealt before the victim's own modifiers; what reached it when the pool did not see it.
	int Carried(Actor victim, int reached)
	{
		return victim == hitVictim && hitTic == level.maptime ? hitDamage : reached;
	}
}

// Bleeding: damage over time on monsters, the same way as burn (DoomerfallBurn.zs) but its own pool, so plasma never
// sets it off. Doom-side live state only, not saved. Each bleeding monster has a ring of 15 slots, one per 0.2 s of
// the next 3 s; Apply adds damage/15 to each, so any number of stacks costs the same. A slot is paid every 7 tics with
// DamageMobj (no inflictor, the applier as source so kills are credited, DMG_DD_DEALT: the bleed is already a share
// of a hit that had the player's bonuses), with a small spurt of the monster's blood.
class DoomerfallBleedRecord
{
	Actor victim, source;
	double slots[15];
	int head, phase;
	double carry;

	double Total()
	{
		double t = 0;
		for (int i = 0; i < 15; i++) t += slots[i];
		return t;
	}
}

class DoomerfallBleed : EventHandler
{
	const Slots = 15;      // 3 s in 0.2 s steps
	const StepTics = 7;    // 0.2 s at 35 tics per second

	Array<DoomerfallBleedRecord> records;

	static DoomerfallBleed Get()
	{
		return DoomerfallBleed(EventHandler.Find("DoomerfallBleed"));
	}

	static void Apply(Actor victim, double damage, Actor source = null)
	{
		if (!victim || victim.player || !victim.bShootable || victim.health <= 0 || damage <= 0) return;
		let h = Get();
		if (!h) return;
		DoomerfallBleedRecord r = null;
		for (int i = 0; i < h.records.Size() && !r; i++) if (h.records[i].victim == victim) r = h.records[i];
		if (!r)
		{
			r = new("DoomerfallBleedRecord");
			r.victim = victim;
			r.phase = h.records.Size() % StepTics;
			h.records.Push(r);
		}
		if (source) r.source = source;
		double per = damage / Slots;
		for (int i = 0; i < Slots; i++) r.slots[i] += per;
	}

	static double Pool(Actor victim)
	{
		let h = Get();
		if (!h || !victim) return 0;
		for (int i = 0; i < h.records.Size(); i++) if (h.records[i].victim == victim) return h.records[i].Total() + h.records[i].carry;
		return 0;
	}

	override void WorldTick()
	{
		int tic = Level.maptime % StepTics;
		for (int i = records.Size() - 1; i >= 0; i--)
		{
			let r = records[i];
			let v = r.victim;
			if (!v || v.health <= 0) { records.Delete(i); continue; }
			if (r.phase != tic) continue;
			double due = r.slots[r.head] + r.carry;
			r.slots[r.head] = 0;
			r.head = (r.head + 1) % Slots;
			int whole = int(due);
			r.carry = due - whole;
			if (whole > 0)
			{
				if (!v.bNoBlood) v.SpawnBlood(v.pos + (0, 0, v.height * 0.6), v.angle, min(whole, 8));
				v.DamageMobj(null, r.source, whole, 'Bleed', DMG_THRUSTLESS | DMG_DD_DEALT);
			}
			if (v && v.health > 0 && r.Total() <= 0)
			{
				// Every slot paid: pay the last fraction with its chance and stop bleeding.
				if (r.carry > 0 && frandom[DoomerfallBleed](0, 1) < r.carry) v.DamageMobj(null, r.source, 1, 'Bleed', DMG_THRUSTLESS | DMG_DD_DEALT);
				records.Delete(i);
			}
		}
	}
}

// ---- The ammo with these effects (100% is the same gun with Regular ammo). Daggerfall's bonus for each is its hit
// (DoomerfallAmmoTiers.cs, Own); Unreached puts the tier's old bonus back on guns the ammo cannot change.

// Normal buckshot or bullets whose only change is on the hit: they mark the hook's hitscan shots.
class DoomerfallAmmoOnHit : DoomerfallAmmoEffect
{
	override int AmmoType() { return 1; }
	override int Tier() { return -1; } // the base, no ammo of its own (never registered)
	virtual double OldBonus() { return 0; }
	virtual double OwnBonus() { return 0; }
	override double Unreached() { return (1 + OldBonus()) / (1 + OwnBonus()); }
	override void Shoot(DDShot shot) { DoomerfallAmmoBullet.MarkHitscan(shot); }
}

// Orichalcum Razor Buckshot: 100% hit, then 100% of it as bleeding over 3 s.
class DoomerfallRazorBuckshot : DoomerfallAmmoOnHit
{
	override int Tier() { return 6; }
	override double OldBonus() { return 0.70; }
	override double BleedShare() { return 1.0; }
}

// Daedric Shells: 150% hit, passes into 1 more enemy, burns for 100% of the hit.
class DoomerfallDaedricShells : DoomerfallAmmoOnHit
{
	override int Tier() { return 9; }
	override double OldBonus() { return 1.00; }
	override double OwnBonus() { return 0.50; }
	override int Pierce() { return 1; }
	override double BurnShare() { return 1.0; }
}

// Dwemer Frag Rounds: 135% hit and 3 fragments, each a third of the hit. (The small explosion is for looks, ammotypes/06.)
class DoomerfallFragRounds : DoomerfallAmmoOnHit
{
	override int AmmoType() { return 0; }
	override int Tier() { return 4; }
	override double OldBonus() { return 0.50; }
	override double OwnBonus() { return 0.35; }
	override int Fragments() { return 3; }
}

// Adamantium Bullets: 120% hit, passes into 1 more enemy.
class DoomerfallAdamantiumBullets : DoomerfallAmmoOnHit
{
	override int AmmoType() { return 0; }
	override int Tier() { return 5; }
	override double OldBonus() { return 0.60; }
	override double OwnBonus() { return 0.20; }
	override int Pierce() { return 1; }
}

// Daedric Bullets: 150% hit, passes into 1 more enemy, burns for 100% of the hit. No fragments.
class DoomerfallDaedricBullets : DoomerfallAmmoOnHit
{
	override int AmmoType() { return 0; }
	override int Tier() { return 9; }
	override double OldBonus() { return 1.00; }
	override double OwnBonus() { return 0.50; }
	override int Pierce() { return 1; }
	override double BurnShare() { return 1.0; }
}
