version "4.14"

// Test only (tools/gunenchant/attr_test.py fake peer, attr_paired.py real Daggerfall), loaded as its own pk3, never
// part of doomerfall.pk3. Intelligence and Personality scale gun enchantment damage (DoomerfallRules.GunEnchantFactor).
//
// gea_spec 1 (fake peer): the harness gives the player the held gun's enchantment lines itself, as Daggerfall would:
//   slot 0  base roll 100-100, no per-level roll, Fire   -> every hit rolls 100, bonus 300
//   slot 1  base roll 10-10, no per-level roll, Ice      -> bonus 30
// gea_spec 0 (paired): Daggerfall's -dfgunenchattrtest has enchanted the held gun; the harness only measures.
//
// Each time Intelligence and Personality (DD_SheetStat 1, 5) settle (unchanged for SettleTics) on a pair other than the
// one just measured, it refills the pools, then makes Hits direct hits on a dummy (a real
// LineAttack puff of the held gun as inflictor) and prints per hit and slot:
//   GEA hit int per slot spent=<pool points spent> dealt=<damage the enchantment dealt>
// then "GEA measured <n> int per", and "GEA done" after gea_count configs. The fake peer sends the next sheet when it
// sees "GEA measured"; Daggerfall's paired test changes the attributes on a timer.
class GeaDummy : Actor
{
	Default
	{
		Health 1000000000;
		Radius 16;
		Height 64;
		+SHOOTABLE
		+ISMONSTER
		+NOGRAVITY
		+NOBLOOD
		+NOPAIN
		+DONTTHRUST
	}
}

class GeaHarness : StaticEventHandler
{
	const SettleTics = 10;
	const Hits = 6;

	int cfg, lastI, lastP, doneI, doneP, stable, hit;
	bool started, done;
	Actor dummy, puff;
	int dealt[2];

	static Inventory Item(Actor p, String kind, int k) { class<Inventory> c = "DoomerfallGunMagic" .. kind .. k; return c ? p.FindInventory(c) : null; }

	static void Set(Actor p, String kind, int k, int amount)
	{
		class<Inventory> c = "DoomerfallGunMagic" .. kind .. k;
		DoomerfallGuns.SetAmount(p, c, amount);
	}

	override void WorldThingDamaged(WorldEvent e)
	{
		// The enchantment's own hit: no inflictor, from the player, of the slot's element.
		if (!dummy || e.Thing != dummy || e.Inflictor || !e.DamageSource || !e.DamageSource.player) return;
		if (e.DamageType == 'Fire') dealt[0] += e.Damage;
		else if (e.DamageType == 'Ice') dealt[1] += e.Damage;
	}

	override void WorldTick()
	{
		if (done || !playeringame[consoleplayer] || !players[consoleplayer].mo) return;
		let p = players[consoleplayer].mo;
		let w = players[consoleplayer].ReadyWeapon;
		players[consoleplayer].cheats |= CF_GODMODE;
		if (!w || DoomerfallGuns.PickupFor(w) == "") { if (level.maptime % 175 == 0) Console.Printf("GEA wait weapon %s", w ? w.GetClassName() : 'none'); return; }
		if (gea_spec && !Item(p, "Info", 0))
		{
			Set(p, "Base", 0, 100 | 100 << 12); Set(p, "Plus", 0, 0); Set(p, "Info", 0, 1 << 8 | 1 << 16);
			Set(p, "Base", 1, 10 | 10 << 12); Set(p, "Plus", 1, 0); Set(p, "Info", 1, 2 << 8 | 1 << 16);
			Console.Printf("GEA spec given, weapon %s", w.GetClassName());
		}
		if (!Item(p, "Info", 0) || !Item(p, "Pool", 0))
		{
			if (level.maptime % 175 == 0) Console.Printf("GEA wait spec, weapon %s", w.GetClassName());
			return;
		}
		if (!dummy)
		{
			dummy = Actor.Spawn('GeaDummy', p.Vec3Angle(96, p.angle, 8));
			Console.Printf("GEA ready weapon %s", w.GetClassName());
		}
		if (!started) { started = true; hit = -1; }
		if (cfg >= gea_count) { Console.Printf("GEA done"); done = true; return; }
		int i = Actor.DD_SheetStat(1), pe = Actor.DD_SheetStat(5);
		if (hit < 0)
		{
			if (i != lastI || pe != lastP) { lastI = i; lastP = pe; stable = 0; return; }
			if (++stable < SettleTics || (cfg > 0 && i == doneI && pe == doneP)) return;
			// Settled: refill both pools so every config starts the same.
			for (int k = 0; k < 2; k++)
			{
				let pool = Item(p, "Pool", k);
				if (pool) pool.Amount = DoomerfallGunMagicPools.MaxPool(p, k) + 1;
			}
			Console.Printf("GEA config %d int %d per %d factor %.4f pools %d %d", cfg, i, pe, DoomerfallRules.GunEnchantFactor(),
				DoomerfallGunMagicPools.MaxPool(p, 0) / 100, DoomerfallGunMagicPools.MaxPool(p, 1) / 100);
			hit = 0;
			return;
		}
		if (level.maptime % 2) return;
		int before[2];
		for (int k = 0; k < 2; k++) { let pool = Item(p, "Pool", k); before[k] = pool ? (pool.Amount - 1) / 100 : -1; dealt[k] = 0; }
		let lp = p.LineAttack(p.angle, 2048, 0, 0, 'Hitscan', 'BulletPuff', LAF_NORANDOMPUFFZ);
		if (lp) puff = lp;
		if (puff) dummy.DamageMobj(puff, p, 1, 'Hitscan');
		for (int k = 0; k < 2; k++)
		{
			let pool = Item(p, "Pool", k);
			if (!Item(p, "Info", k) || !(Item(p, "Info", k).Amount & 0x10000)) continue;
			int after = pool ? (pool.Amount - 1) / 100 : -1;
			Console.Printf("GEA hit %d %d %d spent=%d dealt=%d", i, pe, k, before[k] - after, dealt[k]);
		}
		if (++hit >= Hits)
		{
			Console.Printf("GEA measured %d %d %d", cfg, i, pe);
			cfg++;
			doneI = i; doneP = pe;
			hit = -1;
			stable = 0;
		}
	}
}
