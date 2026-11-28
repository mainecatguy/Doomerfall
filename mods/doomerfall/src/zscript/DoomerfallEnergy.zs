// The Energy Weapons skill in Doom (work/backlog/skills-in-doom.md, Energy Weapons; perks cards 06 and 08).
// Daggerfall sends the live skill in the character sheet; Doom's shared rules (DoomerfallRules.zs, Energy*) turn it
// into the numbers below, and this applies them to shots from a gun whose skill is Energy Weapons
// (DoomerfallWeaponCategory.SkillSlotOf), such as stock Doom's Plasma Rifle and BFG9000 or DRLA's plasma and laser guns.
// Without a Daggerfall character every rule reads off, so a Doom-only game is unchanged.
//
//   damage bonus   every hit from the gun's shots does +x% to others (0 to 50%).
//   splash         25: a hit that is not an explosion (no DMG_EXPLOSION: a plasma ball's impact, a laser's bullet, a BFG
//                  ray) also deals x% of the damage it did to every other live, unfriendly monster within the radius
//                  that the hit enemy can see. Never the player or the hit enemy. Splash damage gets no damage bonus and
//                  never splashes again (its inflictor is a DoomerfallEnergySplash, which is not the gun's shot).
//                  x is 20%, or 10% for a gun whose cone of fire is wider than 5 degrees (DoomerfallEnergyCone: BFG
//                  rays, a few shotguns; DoomerfallRules.EnergySplashShareBp). A piercing beam's hits are on different
//                  enemies, so each splashes at its gun's share. All of one shot's hits on the same enemy (pellets,
//                  a BFG ball's impact and its rays) add up and splash once, when that shot can hit nothing more
//                  (FlushSplash; at most 3 s after the first hit), from where the enemy is then: the same damage in
//                  fewer events. A hitscan shot's hits splash at the start of the next tic.
//   speed          25/50/75/100: the gun's projectiles (generation 0 of the shared shot tag, still flying when their spawn
//                  event runs) fly x% faster. Hitscan guns have no projectiles, so it does nothing for them.
//   burn           a direct hit (any hit of the gun's shots that is not an explosion, so a BFG ray too, but not the
//                  perk's splash or a blast) sets the enemy burning for x% of the damage it did, over 3 s
//                  (DoomerfallBurn, card 07). Stacks without limit.
//   convert        50/75/100: before its own burn is added, a direct hit takes x% of the enemy's remaining burn and
//                  deals it at once (inflictor DoomerfallEnergyBurst: no damage bonus, splash, burn or convert from it).
//   burst          100: the converted damage also bursts out: every other live, unfriendly monster within the radius
//                  that the hit enemy can see starts burning for x% of it. That burn is ordinary burn, so only a later
//                  direct hit converts it (no chain). Never the player.
//
// Which shots are the gun's: the shared shot tag (DoomerfallShots.zs), as for Explosives. Fractional damage rounds with
// the chance of the fraction.
class DoomerfallEnergy : StaticEventHandler
{
	const SkillEnergy = DoomerfallRules.SkillEnergy;
	const EnergyDamageBp = DoomerfallRules.EnergyDamageBp;
	const EnergySplashBp = DoomerfallRules.EnergySplashBp;
	const EnergySplashRadius = DoomerfallRules.EnergySplashRadius;
	const EnergySpeedBp = DoomerfallRules.EnergySpeedBp;

	// A perk rule's value (DoomerfallRules.Get: Doom applies the rule to Daggerfall's character sheet), 0 if off.
	clearscope static int Rule(int index)
	{
		return DoomerfallRules.Get(index);
	}

	// damage * factor, rounding the fraction up with its chance; at least minimum.
	static int Scale(int damage, double factor, int minimum = 1)
	{
		double x = damage * factor;
		int whole = int(x);
		if (frandom[DoomerfallEnergy](0, 1) < x - whole) whole++;
		return max(minimum, whole);
	}

	int logged;
	static void Log(String msg)
	{
		let h = Get();
		let all = CVar.FindCVar("dd_perklog");
		if (!h || (h.logged >= 200 && !(all && all.GetBool()))) return;
		h.logged++;
		DDLog.Debug(String.Format("energy: %s", msg));
	}

	static DoomerfallEnergy Get()
	{
		return DoomerfallEnergy(StaticEventHandler.Find("DoomerfallEnergy"));
	}

	// Whether damage this player deals through this inflictor came from an Energy Weapons gun: the shot's tag, or the
	// held gun for a bullet's puff (DoomerfallShots.Find). Splash is not the gun's shot.
	static bool FromGun(Actor player, Actor inflictor)
	{
		class<Weapon> gun;
		DoomerfallShotTag tag;
		return GunOf(player, inflictor, gun, tag);
	}

	// FromGun, also naming the gun and the shot's tag (null for a bullet's puff).
	static bool GunOf(Actor player, Actor inflictor, out class<Weapon> gun, out DoomerfallShotTag tag)
	{
		if (!inflictor || inflictor is "DoomerfallEnergySplash" || inflictor is "DoomerfallEnergyBurst") return false;
		int skill;
		return DoomerfallShots.Find(player, inflictor, gun, skill, tag) && skill == SkillEnergy;
	}

	// Hits waiting to splash: one per enemy and shot, splashed once that shot can hit nothing more (FlushSplash).
	Array<DoomerfallEnergyPending> pending;
	const MaxHoldTics = 105; // a shot whose actors linger longer than 3 s splashes anyway

	override void WorldUnloaded(WorldEvent e)
	{
		pending.Clear();
	}

	override void WorldTick()
	{
		FlushSplash();
		if (!DoomerfallRules.HasCharacter()) return; // Rules come from Daggerfall's character only.
		for (int i = 0; i < MAXPLAYERS; i++)
		{
			let mo = playeringame[i] ? players[i].mo : null;
			if (mo && mo.health > 0 && !mo.FindInventory("DoomerfallEnergyPerks")) mo.GiveInventory("DoomerfallEnergyPerks", 1);
		}
	}

	// Projectile speed: the gun's own projectiles, as they start flying.
	override void WorldThingSpawned(WorldEvent e)
	{
		let m = e.Thing;
		if (!m || !m.bMissile || !m.target || !m.target.player) return;
		int bp = Rule(EnergySpeedBp);
		if (bp <= 0) return;
		let tag = DoomerfallShots.Tag(m); // tags it now if DoomerfallShots has not yet; safe to repeat
		if (!tag || tag.generation != 0 || tag.skill != SkillEnergy || tag.shooter != m.target) return;
		double f = 1 + bp / 10000.;
		double before = m.vel.Length();
		m.vel *= f;
		m.Speed *= f;
		Log(String.Format("speed %s x%.4f %.2f -> %.2f tic %d", m.GetClassName(), f, before, m.vel.Length(), level.maptime));
	}

	// Splash and burn: a hit from the gun's shots that is not an explosion.
	override void WorldThingDamaged(WorldEvent e)
	{
		let victim = e.Thing;
		let src = e.DamageSource;
		if (e.Damage <= 0 || !victim || victim.player || !src || !src.player || src.player.mo != src) return;
		if (e.DamageFlags & DMG_EXPLOSION) return;
		class<Weapon> gun;
		DoomerfallShotTag tag;
		if (!GunOf(src, e.Inflictor, gun, tag)) return;
		QueueSplash(e, victim, src, gun, tag ? tag.fireTic : level.maptime);
		DoomerfallEnergyBurn.Hit(victim, src, e.Damage);
	}

	// Adds the hit to its shot's pending splash on this enemy, or starts one there.
	void QueueSplash(WorldEvent e, Actor victim, Actor src, class<Weapon> gun, int fireTic)
	{
		int bp = DoomerfallRules.EnergySplashShareBp(DoomerfallEnergyCone.Wide(gun)), radius = Rule(EnergySplashRadius);
		if (bp <= 0 || radius <= 0) return;
		for (int i = 0; i < pending.Size(); i++)
		{
			let p = pending[i];
			if (p.victim == victim && p.src == src && p.gun == gun && p.fireTic == fireTic)
			{
				p.damage += e.Damage;
				p.hits++;
				return;
			}
		}
		let p = new("DoomerfallEnergyPending");
		p.victim = victim;
		p.src = src;
		p.gun = gun;
		p.fireTic = fireTic;
		p.type = e.DamageType;
		p.inflictor = e.Inflictor ? e.Inflictor.GetClassName() : 'None';
		p.centre = victim.pos + (0, 0, victim.height / 2);
		p.height = victim.height;
		p.damage = e.Damage;
		p.hits = 1;
		p.firstHit = level.maptime;
		p.bp = bp;
		p.radius = radius;
		pending.Push(p);
	}

	// Splashes each pending entry whose shot can hit nothing more: none of its actors is a live projectile, and its
	// fired projectile is gone (a BFG ball fires its rays from its death states, so it counts until it is removed).
	// A hitscan shot has no such actor, so its hits splash at the start of the next tic.
	void FlushSplash()
	{
		if (pending.Size() == 0) return;
		let shots = DoomerfallShots(StaticEventHandler.Find("DoomerfallShots"));
		Array<DoomerfallShotTag> live;
		for (int i = 0; shots && i < shots.tagged.Size(); i++)
		{
			let a = shots.tagged[i];
			let t = a ? DoomerfallShotTag.Of(a) : null;
			if (t && !t.carrier && (t.generation == 0 || a.bMissile)) live.Push(t);
		}
		// Splash damage never queues more (its inflictor is not the gun's shot), but collect first in case a handler hits.
		Array<DoomerfallEnergyPending> now;
		for (int i = pending.Size() - 1; i >= 0; i--)
		{
			let p = pending[i];
			if (p.firstHit >= level.maptime) continue; // hits of this tic may still be coming
			bool going = false;
			for (int j = 0; j < live.Size() && !going; j++)
				going = live[j].shooter == p.src && live[j].gun == p.gun && live[j].fireTic == p.fireTic;
			if (going && level.maptime - p.firstHit < MaxHoldTics) continue;
			now.Push(p);
			pending.Delete(i);
		}
		for (int i = now.Size() - 1; i >= 0; i--) Splash(now[i]);
	}

	void Splash(DoomerfallEnergyPending p)
	{
		if (!p.src) return;
		if (p.victim) { p.centre = p.victim.pos + (0, 0, p.victim.height / 2); p.height = p.victim.height; } // where it is now
		Vector3 centre = p.centre;
		int radius = p.radius;
		let splash = Actor.Spawn("DoomerfallEnergySplash", centre); // no target: not a shot of the player's (untagged)
		Actor eye = p.victim ? p.victim : splash; // sight from the hit enemy, or from where it was if it is gone
		Array<Actor> near;
		let it = BlockThingsIterator.CreateFromPos(centre.x, centre.y, centre.z - radius, p.height + 2 * radius, radius, false);
		while (it.Next())
		{
			let mo = it.thing;
			if (!mo || mo == p.victim || mo.player || !mo.bIsMonster || !mo.bShootable || mo.health <= 0 || mo.bFriendly) continue;
			Vector3 d = mo.pos + (0, 0, mo.height / 2) - centre;
			if (d.xy.Length() - mo.radius > radius || abs(d.z) - mo.height / 2 > radius) continue;
			if (!eye.CheckSight(mo, SF_IGNOREVISIBILITY)) continue;
			near.Push(mo);
		}
		if (near.Size() == 0) { splash.Destroy(); return; }

		int total = 0;
		for (int i = 0; i < near.Size(); i++)
		{
			if (!near[i] || near[i].health <= 0) continue;
			int amount = Scale(p.damage, p.bp / 10000., 0);
			if (amount <= 0) continue;
			total += near[i].DamageMobj(splash, p.src, amount, p.type, DMG_THRUSTLESS);
		}
		Log(String.Format("splash from %s hit %d by %s: %d enemies within %d took %d (%d bp each) hits %d gun %s shot %d tid %d tic %d",
			p.victim ? p.victim.GetClassName() : 'None', p.damage, p.inflictor, near.Size(), radius, total, p.bp, p.hits,
			p.gun ? p.gun.GetClassName() : 'None', p.fireTic, p.victim ? p.victim.tid : 0, level.maptime));
	}
}

// One enemy's pending splash from one shot (DoomerfallEnergy.QueueSplash): the shot's hits on it so far. The damage
// type is the first hit's.
class DoomerfallEnergyPending play
{
	Actor victim, src;
	class<Weapon> gun;
	int fireTic;
	Name type, inflictor;
	Vector3 centre;
	double height;
	int damage, hits, bp, radius, firstHit;
}

// On the player while Daggerfall's character is loaded: the damage bonus.
class DoomerfallEnergyPerks : Inventory
{
	Default
	{
		Inventory.MaxAmount 1;
		+INVENTORY.UNDROPPABLE
		+INVENTORY.UNTOSSABLE
		+INVENTORY.UNCLEARABLE
	}

	override void ModifyDamage(int damage, Name damageType, out int newdamage, bool passive, Actor inflictor, Actor source, int flags)
	{
		// Active: source is the actor being hit. The player's hits on others only.
		if (passive || damage <= 0 || !owner || !owner.player || source == owner) return;
		int bp = DoomerfallEnergy.Rule(DoomerfallEnergy.EnergyDamageBp);
		if (bp <= 0 || !DoomerfallEnergy.FromGun(owner, inflictor)) return;
		double factor = 1 + bp / 10000.;
		newdamage = DoomerfallEnergy.Scale(damage, factor);
		DoomerfallEnergy.Log(String.Format("hit %s %s: %d -> %d (x%.4f) tic %d by %s", source ? source.GetClassName() : 'None',
			(flags & DMG_EXPLOSION) ? "explosion" : "direct", damage, newdamage, factor, level.maptime, inflictor.GetClassName()));
	}
}

// The inflictor of one splash: so splash damage is told apart from the gun's own hits. Invisible, gone in a moment.
class DoomerfallEnergySplash : Actor
{
	Default
	{
		+NOBLOCKMAP
		+NOGRAVITY
		+NOINTERACTION
		+NOTONAUTOMAP
	}
	States { Spawn: TNT1 A 2; Stop; }
}
