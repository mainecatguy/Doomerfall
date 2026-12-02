version "4.14"

// Gun damage enchantments (gunenchant.py run). Waits until Daggerfall's test has enchanted the held gun and Doom holds
// its spec lines (DoomerfallGunMagicInfo0), then, in front of the player, spawns a monster that cannot die or move and:
//   phase 1  40 direct hits, one every 3 tics, each a hitscan LineAttack by the player (a bullet of the held gun)
//   phase 2  one explosion-flagged hit and one hit with no inflictor (burn, perks): neither may spend
//   phase 3  18 s with no hits: the pools refill
// It prints each pool every second (GMPOOL), and GMHARNESSDONE at the end.
class GMHarness : StaticEventHandler
{
	int worlds, start, phase2;
	Actor dummy, lastPuff;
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
			if (level.maptime % 175 == 0) Console.Printf("GMWAIT info %d base %d pool %d handler %d", info ? p.CountInv(info) : -1, p.CountInv("DoomerfallGunMagicBase0"), Pool(p, 0) ? 1 : 0, StaticEventHandler.Find("DoomerfallGunMagicPools") ? 1 : 0);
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
			dummy = Actor.Spawn('Cyberdemon', p.Vec3Angle(200, p.angle)); // not DRLA's spawner, which replaces itself
			if (dummy) { dummy.health = 100000000; dummy.Speed = 0; dummy.bNoPain = true; } // not friendly: the player cannot hurt a friend
			Console.Printf("GMSPAWN %s", dummy ? dummy.GetClassName() : 'none');
			Pools(p, "start");
		}
		if (!dummy) return;
		if (t > 0 && t <= 120 && t % 3 == 0)
		{
			// A real hitscan from the player: Doom makes the puff the inflictor, as for a bullet of the held gun.
			int before = dummy.health;
			// The puff comes from a real LineAttack (Doom marks it a puff), then hits the dummy as a bullet's puff does, so
			// walls between them do not matter.
			let puff = p.LineAttack(p.angle, 2048, 0, 0, 'Hitscan', 'BulletPuff', LAF_NORANDOMPUFFZ);
			if (puff) lastPuff = puff;
			if (lastPuff) dummy.DamageMobj(lastPuff, p, 10, 'Hitscan');
			Console.Printf("GMHIT %d took %d puff %s", t / 3, before - dummy.health, lastPuff ? lastPuff.GetClassName() : 'none');
			Pools(p, "hit");
		}
		if (t == 140)
		{
			Pools(p, "beforesplash");
			if (!lastPuff) lastPuff = p.LineAttack(p.AngleTo(dummy), 2048, p.PitchTo(dummy, p.player.viewheight, dummy.height / 2), 0, 'Hitscan', 'BulletPuff', LAF_NORANDOMPUFFZ);
			Console.Printf("GMSPLASH with puff %s", lastPuff ? lastPuff.GetClassName() : 'none');
			if (lastPuff) dummy.DamageMobj(lastPuff, p, 10, 'None', DMG_EXPLOSION);
			dummy.DamageMobj(null, p, 10, 'Fire', DMG_THRUSTLESS);
			Pools(p, "aftersplash");
		}
		if (t > 140 && t % 35 == 0) Pools(p, "refill");
		if (t == 140 + 35 * 18) { Console.Printf("GMHARNESSDONE"); done = true; }
	}
}
