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
//                  enemies, so each splashes at its gun's share. One shot's hits on the same enemy in the same tic
//                  (pellets, BFG rays) add up and splash once at the end of that tic (DoomerfallEnergySplasher).
//   speed          25/50/75/100: the gun's projectiles (generation 0 of the shared shot tag, still flying when their spawn
//                  event runs) fly x% faster. Hitscan guns have no projectiles, so it does nothing for them.
//   burn           a direct hit (any hit of the gun's shots that is not an explosion, so a BFG ray too, but not the
//                  perk's splash or a blast) sets the enemy burning for x% of the damage it did, over 3 s
//                  (DoomerfallBurn, card 07). Stacks without limit.
//   convert        50/75/100: before its own burn is added, a direct hit takes 20/40/40% of the enemy's remaining burn
//                  and splits it: direct damage to the hit enemy (half, half, none) and an explosion (half, half, all)
//                  that deals its amount to every live, unfriendly monster within 85 units that the hit enemy can see,
//                  the hit enemy included, and sets each burning for 40% of it (DoomerfallEnergyBurn). Inflictor
//                  DoomerfallEnergyBurst: no damage bonus, splash, burn or convert from it, so no chain. Never the player.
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

	override void WorldTick()
	{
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
		int bp = DoomerfallRules.EnergySplashShareBp(DoomerfallEnergyCone.Wide(gun)), radius = Rule(EnergySplashRadius);
		if (bp > 0 && radius > 0) DoomerfallEnergySplasher.Get().Add(e, victim, src, gun, tag ? tag.fireTic : level.maptime, bp, radius);
		DoomerfallEnergyBurn.Hit(victim, src, e.Damage);
	}
}

// The end of each tic for Energy Weapons splash (DoomerfallEnergy): hits are added as they land, and this thinker, on
// the last statnum, ticks after every actor already in the level, so it splashes them in the tic they landed. One
// shot's hits on the same enemy that tic (pellets, BFG rays) add up and splash once, from where the enemy was first hit
// that tic: the same damage in fewer events. A projectile spawned this tic ticks after this thinker; if it hits at once,
// that hit splashes at the end of the next tic. Pending hits are this thinker's fields, so a save keeps them.
class DoomerfallEnergySplasher : Thinker
{
	// One entry per enemy and shot (gun and fire tic). The damage type is the first hit's.
	Array<Actor> victim, src;
	Array<Name> gun, type, inflictor;
	Array<int> fireTic, damage, hits, bp, radius;
	Array<double> cx, cy, cz, height;

	static DoomerfallEnergySplasher Get()
	{
		let it = ThinkerIterator.Create("DoomerfallEnergySplasher", MAX_STATNUM);
		let t = DoomerfallEnergySplasher(it.Next());
		if (!t)
		{
			t = new("DoomerfallEnergySplasher");
			t.ChangeStatNum(MAX_STATNUM);
		}
		return t;
	}

	void Add(WorldEvent e, Actor v, Actor s, class<Weapon> g, int tic, int share, int r)
	{
		Name gn = g ? g.GetClassName() : 'None';
		for (int i = 0; i < victim.Size(); i++)
		{
			if (victim[i] == v && src[i] == s && gun[i] == gn && fireTic[i] == tic)
			{
				damage[i] += e.Damage;
				hits[i]++;
				return;
			}
		}
		victim.Push(v); src.Push(s); gun.Push(gn); type.Push(e.DamageType);
		inflictor.Push(e.Inflictor ? e.Inflictor.GetClassName() : 'None');
		fireTic.Push(tic); damage.Push(e.Damage); hits.Push(1); bp.Push(share); radius.Push(r);
		cx.Push(v.pos.x); cy.Push(v.pos.y); cz.Push(v.pos.z + v.height / 2); height.Push(v.height);
	}

	override void Tick()
	{
		int n = victim.Size();
		if (n == 0) return;
		// Splash damage never adds entries (its inflictor is not the gun's shot); entries added meanwhile stay for later.
		for (int i = 0; i < n; i++) Splash(i);
		victim.Delete(0, n); src.Delete(0, n); gun.Delete(0, n); type.Delete(0, n); inflictor.Delete(0, n);
		fireTic.Delete(0, n); damage.Delete(0, n); hits.Delete(0, n); bp.Delete(0, n); radius.Delete(0, n);
		cx.Delete(0, n); cy.Delete(0, n); cz.Delete(0, n); height.Delete(0, n);
	}

	void Splash(int k)
	{
		let v = victim[k], s = src[k];
		if (!s) return;
		Vector3 centre = (cx[k], cy[k], cz[k]);
		int r = radius[k];
		let splash = Actor.Spawn("DoomerfallEnergySplash", centre); // no target: not a shot of the player's (untagged)
		Actor eye = v ? v : splash; // sight from the hit enemy, or from where it was if it is gone
		Array<Actor> near;
		let it = BlockThingsIterator.CreateFromPos(centre.x, centre.y, centre.z - r, height[k] + 2 * r, r, false);
		while (it.Next())
		{
			let mo = it.thing;
			if (!mo || mo == v || mo.player || !mo.bIsMonster || !mo.bShootable || mo.health <= 0 || mo.bFriendly) continue;
			Vector3 d = mo.pos + (0, 0, mo.height / 2) - centre;
			if (d.xy.Length() - mo.radius > r || abs(d.z) - mo.height / 2 > r) continue;
			if (!eye.CheckSight(mo, SF_IGNOREVISIBILITY)) continue;
			near.Push(mo);
		}
		if (near.Size() == 0) { splash.Destroy(); return; }

		int total = 0;
		for (int i = 0; i < near.Size(); i++)
		{
			if (!near[i] || near[i].health <= 0) continue;
			int amount = DoomerfallEnergy.Scale(damage[k], bp[k] / 10000., 0);
			if (amount <= 0) continue;
			total += near[i].DamageMobj(splash, s, amount, type[k], DMG_THRUSTLESS | DMG_DD_DEALT); // sized from a dealt (boosted) hit
		}
		DoomerfallEnergy.Log(String.Format("splash from %s hit %d by %s: %d enemies within %d took %d (%d bp each) hits %d gun %s shot %d tid %d tic %d",
			v ? v.GetClassName() : 'None', damage[k], inflictor[k], near.Size(), r, total, bp[k], hits[k], gun[k], fireTic[k],
			v ? v.tid : 0, level.maptime));
	}
}

// On the player while Daggerfall's character is loaded: the damage bonus.
class DoomerfallEnergyPerks : DoomerfallHitPart
{
	Default
	{
		Inventory.MaxAmount 1;
		+INVENTORY.UNDROPPABLE
		+INVENTORY.UNTOSSABLE
		+INVENTORY.UNCLEARABLE
	}

	int hitBp;
	bool hitBlast;
	Actor hitBy;

	// A hit of the gun's on another (DoomerfallDamagePool): the skill's damage into the increased pool.
	override void AddHit(DoomerfallDamagePool pool, int damage, Actor inflictor, Actor victim, int flags)
	{
		hitBp = 0;
		if (!owner || !owner.player) return;
		int bp = DoomerfallEnergy.Rule(DoomerfallEnergy.EnergyDamageBp);
		if (bp <= 0 || !DoomerfallEnergy.FromGun(owner, inflictor)) return;
		hitBp = bp;
		hitBlast = flags & DMG_EXPLOSION;
		hitBy = inflictor;
		pool.AddIncreased(bp);
	}

	override void Dealt(int damage, int dealt, Actor victim)
	{
		if (hitBp <= 0) return;
		DoomerfallEnergy.Log(String.Format("hit %s %s: %d -> %d (x%.4f) tic %d by %s", victim ? victim.GetClassName() : 'None',
			hitBlast ? "explosion" : "direct", damage, dealt, 1 + hitBp / 10000., level.maptime, hitBy ? hitBy.GetClassName() : 'None'));
		hitBp = 0;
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
