version "4.14"

// Gun damage enchantments (gunenchant.py run). Waits until Daggerfall's test has enchanted the held gun and Doom holds
// its spec lines (DoomerfallGunMagicInfo0), then, in front of the player, spawns a monster that cannot die or move and:
//   phase 1  40 direct hits, one every 3 tics, each through a bullet puff as the player (a hitscan hit of the held gun)
//   phase 2  one explosion-flagged hit and one hit with no inflictor (burn, perks): neither may spend
//   phase 3  18 s with no hits: the pools refill
// It prints each pool every second (GMPOOL), and GMHARNESSDONE at the end.
class GMHarness : StaticEventHandler
{
	int worlds, start, phase2;
	Actor dummy;
	bool done;

	override void WorldLoaded(WorldEvent e) { worlds++; Console.Printf("GMWORLD %d save %d", worlds, e.IsSaveGame); }

	static Inventory Pool(Actor p, int k) { class<Inventory> c = "DoomerfallGunMagicPool" .. k; return c ? p.FindInventory(c) : null; }

	void Pools(Actor p, String tag)
	{
		for (int k = 0; k < 2; k++)
		{
			let pool = Pool(p, k);
			Console.Printf("GMPOOL %s t %d slot %d pool %d max %d", tag, level.maptime - start, k, pool ? (pool.Amount - 1) / 100 : -1, DoomerfallGunMagicPools.MaxPool(p, k) / 100);
		}
	}

	override void WorldTick()
	{
		if (done || worlds < 1 || !playeringame[0] || !players[0].mo) return;
		let p = players[0].mo;
		players[0].cheats |= CF_GODMODE;
		class<Inventory> info = "DoomerfallGunMagicInfo0";
		if (!start)
		{
			if (!info || !p.FindInventory(info) || !Pool(p, 0)) return;
			start = level.maptime + 70;
			let w = players[0].ReadyWeapon;
			Console.Printf("GMREADY weapon %s", w ? w.GetClassName() : 'none');
			return;
		}
		int t = level.maptime - start;
		if (t < 0) return;
		if (t == 0)
		{
			dummy = Actor.Spawn('Cyberdemon', p.Vec3Angle(200, p.angle), ALLOW_REPLACE);
			if (dummy) { dummy.health = 100000000; dummy.bFriendly = true; dummy.Speed = 0; dummy.bNoPain = true; }
			Console.Printf("GMSPAWN %s", dummy ? dummy.GetClassName() : 'none');
			Pools(p, "start");
		}
		if (!dummy) return;
		if (t > 0 && t <= 120 && t % 3 == 0)
		{
			let puff = Actor.Spawn('BulletPuff', dummy.pos + (0, 0, 40));
			if (puff) { puff.bIsPuff = true; puff.target = p; }
			int taken = dummy.DamageMobj(puff, p, 10, 'Hitscan');
			if (puff) puff.Destroy();
			Console.Printf("GMHIT %d took %d", t / 3, taken);
			Pools(p, "hit");
		}
		if (t == 140)
		{
			Pools(p, "beforesplash");
			let puff = Actor.Spawn('BulletPuff', dummy.pos + (0, 0, 40));
			if (puff) { puff.bIsPuff = true; puff.target = p; }
			dummy.DamageMobj(puff, p, 10, 'None', DMG_EXPLOSION);
			if (puff) puff.Destroy();
			dummy.DamageMobj(null, p, 10, 'Fire', DMG_THRUSTLESS);
			Pools(p, "aftersplash");
		}
		if (t > 140 && t % 35 == 0) Pools(p, "refill");
		if (t == 140 + 35 * 18) { Console.Printf("GMHARNESSDONE"); done = true; }
	}
}
