// Plasma burn, the Energy Weapons skill's burn perks (work/backlog/skills-in-doom.md, Energy Weapons; perks card 08;
// owner 2026-12-04 for 50 to 100). Doom's shared rules turn the live skill from Daggerfall's character sheet into the
// numbers (DoomerfallRules.zs, EnergyBurn* ...); this applies them through the general burn system (DoomerfallBurn.zs,
// card 07). DoomerfallEnergy calls Hit for each direct hit of an Energy Weapons gun's shots (not an explosion, not the
// perk's splash, not this file's explosion).
//
//   25+   the hit enemy burns for BurnBp of the hit's damage over 3 s, stacking without limit.
//   50+   first, ConvertBp of the enemy's remaining burn is taken out of its pool (so a hit never converts its own burn).
//         BurstBp of what was taken explodes; the rest is dealt at once to the hit enemy (direct damage, no burn).
//         The explosion deals its amount to every live, unfriendly monster within BurstRadius that the hit enemy can
//         see, the hit enemy included, and sets each burning for EnergyBlastBurnBp of that amount. No falloff. It goes
//         off at the end of the tic (DoomerfallEnergyBlaster below), together with the tic's other explosions.
//         Never the player. Its burn is ordinary burn: only a later direct hit converts it, so explosions never chain.
//         Dealt with DMG_DD_DEALT: the hit that sized the burn already had the player's multipliers.
class DoomerfallEnergyBurn play
{
	const EnergyBurnBp = DoomerfallRules.EnergyBurnBp;
	const EnergyConvertBp = DoomerfallRules.EnergyConvertBp;
	const EnergyBurstBp = DoomerfallRules.EnergyBurstBp;
	const EnergyBurstRadius = DoomerfallRules.EnergyBurstRadius;

	static void Hit(Actor victim, Actor src, int damage)
	{
		int burnBp = DoomerfallEnergy.Rule(EnergyBurnBp);
		if (burnBp <= 0 || !victim) return;
		int convertBp = DoomerfallEnergy.Rule(EnergyConvertBp);
		// A hit that kills still converts (its record lives until the next tick): nothing is dealt to the corpse, but
		// the explosion still goes off around it.
		if (convertBp > 0)
		{
			double before = DoomerfallBurn.Pool(victim);
			double taken = before > 0 ? DoomerfallBurn.Take(victim, convertBp / 10000.) : 0;
			if (taken > 0)
			{
				int burstBp = DoomerfallEnergy.Rule(EnergyBurstBp), radius = DoomerfallEnergy.Rule(EnergyBurstRadius);
				double direct = burstBp > 0 && radius > 0 ? taken * (10000 - clamp(burstBp, 0, 10000)) / 10000. : taken;
				double blast = taken - direct;
				Vector3 centre = victim.pos + (0, 0, victim.height / 2);
				double height = victim.height;
				int dealt = 0, amount = Round(direct);
				if (amount > 0 && victim.health > 0)
				{
					let inflictor = Actor.Spawn("DoomerfallEnergyBurst", centre);
					dealt = victim.DamageMobj(inflictor, src, amount, 'Fire', DMG_THRUSTLESS | DMG_DD_DEALT);
				}
				if (blast > 0) DoomerfallEnergyBlaster.Get().Add(victim, src, centre, height, blast, radius);
				DoomerfallEnergy.Log(String.Format("convert %s: took %.3f of its burn %.3f, direct %.3f dealt %d; explosion %.3f tic %d",
					victim ? victim.GetClassName() : 'None', taken, before, direct, dealt, blast, level.maptime));
			}
		}
		if (!victim || victim.health <= 0) return;
		double burn = damage * burnBp / 10000.;
		DoomerfallBurn.Apply(victim, burn, src);
		DoomerfallEnergy.Log(String.Format("burn %s hit %d: +%.2f burn, pool %.2f tic %d", victim.GetClassName(), damage, burn,
			DoomerfallBurn.Pool(victim), level.maptime));
	}

	// x rounded down, plus 1 with the chance of the fraction.
	static int Round(double x)
	{
		int whole = int(x);
		if (frandom[DoomerfallEnergy](0, 1) < x - whole) whole++;
		return whole;
	}

}

// The end of each tic for Energy Weapons explosions (DoomerfallEnergyBurn): explosions are added as hits convert, and
// this thinker, on the last statnum, sets them off together in the tic they were made (as DoomerfallEnergySplasher does
// for splash). Each explosion catches its hit enemy and every live, unfriendly monster within its radius that the hit
// enemy can see (or that its spot can see, if the enemy is gone). An enemy caught by several explosions in one tic
// (a BFG's rays) takes their amounts added up in one hit, and burn of EnergyBlastBurnBp of that sum: the same damage
// and burn in fewer damage events, so a BFG into a burning pack stays cheap. Pending explosions are this thinker's
// fields, so a save keeps them.
class DoomerfallEnergyBlaster : Thinker
{
	const GroupSpan = 512; // explosions whose spots lie within this of a group's first one share one blockmap search

	Array<Actor> victim, src;
	Array<double> amount, cx, cy, cz, height;
	Array<int> radius;

	static DoomerfallEnergyBlaster Get()
	{
		let it = ThinkerIterator.Create("DoomerfallEnergyBlaster", MAX_STATNUM);
		let t = DoomerfallEnergyBlaster(it.Next());
		if (!t)
		{
			t = new("DoomerfallEnergyBlaster");
			t.ChangeStatNum(MAX_STATNUM);
		}
		return t;
	}

	void Add(Actor v, Actor s, Vector3 centre, double h, double a, int r)
	{
		victim.Push(v); src.Push(s); amount.Push(a); radius.Push(r);
		cx.Push(centre.x); cy.Push(centre.y); cz.Push(centre.z); height.Push(h);
	}

	override void Tick()
	{
		int n = victim.Size();
		if (n == 0) return;
		// Explosion damage converts nothing (its inflictor is not the gun's shot), so no explosions are added meanwhile.
		Array<bool> done;
		done.Resize(n);
		for (int i = 0; i < n; i++)
		{
			if (done[i]) continue;
			Array<int> group;
			for (int k = i; k < n; k++)
			{
				if (done[k] || abs(cx[k] - cx[i]) > GroupSpan || abs(cy[k] - cy[i]) > GroupSpan) continue;
				done[k] = true;
				group.Push(k);
			}
			Explode(group);
		}
		victim.Delete(0, n); src.Delete(0, n); amount.Delete(0, n); radius.Delete(0, n);
		cx.Delete(0, n); cy.Delete(0, n); cz.Delete(0, n); height.Delete(0, n);
	}

	void Explode(Array<int> group)
	{
		int g = group.Size();
		// The group's box, and one inflictor per explosion (also its flame puff).
		double x0 = cx[group[0]], x1 = x0, y0 = cy[group[0]], y1 = y0, z0 = cz[group[0]], z1 = z0;
		Array<Actor> burst, eye;
		Array<int> caught;
		int most = 0;
		for (int j = 0; j < g; j++)
		{
			int k = group[j], r = radius[k];
			x0 = min(x0, cx[k] - r); x1 = max(x1, cx[k] + r); y0 = min(y0, cy[k] - r); y1 = max(y1, cy[k] + r);
			z0 = min(z0, cz[k] - r - height[k] / 2); z1 = max(z1, cz[k] + r + height[k] / 2);
			most = max(most, r);
			let b = DoomerfallEnergyBurst(Actor.Spawn("DoomerfallEnergyBurst", (cx[k], cy[k], cz[k])));
			if (b) b.Show(r);
			burst.Push(b);
			eye.Push(victim[k] ? victim[k] : Actor(b));
			caught.Push(0);
		}
		// Who takes what: each monster in the box adds up every explosion of the group that catches it.
		Array<Actor> hit;
		Array<double> total;
		Array<int> by;
		let it = BlockThingsIterator.CreateFromPos((x0 + x1) / 2, (y0 + y1) / 2, z0, z1 - z0, max(x1 - x0, y1 - y0) / 2, false);
		while (it.Next())
		{
			let mo = it.thing;
			if (!mo || mo.player || !mo.bShootable || mo.health <= 0) continue;
			double sum = 0;
			int first = -1;
			for (int j = 0; j < g; j++)
			{
				int k = group[j];
				if (mo != victim[k])
				{
					if (!mo.bIsMonster || mo.bFriendly) continue;
					Vector3 d = mo.pos + (0, 0, mo.height / 2) - (cx[k], cy[k], cz[k]);
					if (d.xy.Length() - mo.radius > radius[k] || abs(d.z) - mo.height / 2 > radius[k]) continue;
					if (!eye[j] || !eye[j].CheckSight(mo, SF_IGNOREVISIBILITY)) continue;
				}
				sum += amount[k];
				caught[j]++;
				if (first < 0) first = j;
			}
			if (first < 0) continue;
			hit.Push(mo); total.Push(sum); by.Push(first);
		}
		int dealt = 0;
		for (int i = 0; i < hit.Size(); i++)
		{
			let mo = hit[i];
			if (!mo || mo.health <= 0) continue;
			int k = group[by[i]], n = DoomerfallEnergyBurn.Round(total[i]);
			if (n > 0) dealt += mo.DamageMobj(burst[by[i]], src[k], n, 'Fire', DMG_THRUSTLESS | DMG_DD_DEALT);
			if (mo && mo.health > 0) DoomerfallBurn.Apply(mo, total[i] * DoomerfallRules.EnergyBlastBurnBp / 10000., src[k]);
		}
		for (int j = 0; j < g; j++)
		{
			int k = group[j];
			DoomerfallEnergy.Log(String.Format("explosion of %s %.3f caught %d burn %.3f tid %d tic %d", victim[k] ? victim[k].GetClassName() : 'None',
				amount[k], caught[j], amount[k] * DoomerfallRules.EnergyBlastBurnBp / 10000., victim[k] ? victim[k].tid : 0, level.maptime));
		}
		DoomerfallEnergy.Log(String.Format("explosions %d caught %d enemies, dealt %d tic %d", g, hit.Size(), dealt, level.maptime));
	}
}

// The inflictor of converted burn damage (direct and explosion), and the explosion's look: a puff of the burn flames
// (DoomerfallBurnFlame) thrown out to its radius. No target, so it is never one of the player's shots: no damage bonus,
// splash, burn or conversion comes from it.
class DoomerfallEnergyBurst : Actor
{
	Default
	{
		+NOBLOCKMAP
		+NOGRAVITY
		+NOINTERACTION
		+NOTONAUTOMAP
	}
	States { Spawn: TNT1 A 2; Stop; }

	void Show(int radius)
	{
		if (!DoomerfallBurnLook.Enabled()) return;
		// 8 flames, 7 actors per explosion after the centre: light enough for a BFG blast across a burning pack.
		let c = Actor.Spawn("DoomerfallBurnFlame", pos, NO_REPLACE);
		if (c) c.scale = (1.2, 1.2);
		double speed = radius / 24.0; // reaches the radius as the flames die
		for (int k = 0; k < 7; k++)
		{
			double a = k * (360.0 / 7) + FRandom[DoomerfallBurnLook](-20, 20);
			let f = Actor.Spawn("DoomerfallBurnFlame", pos, NO_REPLACE);
			if (!f) continue;
			f.scale = (0.8, 0.8);
			f.vel = (cos(a) * speed, sin(a) * speed, FRandom[DoomerfallBurnLook](0.5, 1.5));
		}
	}
}
