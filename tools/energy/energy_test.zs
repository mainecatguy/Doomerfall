version "4.10"

// Test harness for the Energy Weapons perks (tools/energy/energy_test.py). Not part of the game.
// Burn rule sets (card 08) wait 140 tics after the last shot so every burn has paid out. The last set, "stress", burns
// a dense 20 x 20 pack (EnTestMonster, 20 units apart) and fires bursts into it (see Stress).
// For each rule set and gun it asks the fake Daggerfall peer for the rules ("ENTEST want <cfg>"), waits until Doom reads
// them, selects the gun, puts the player back at the start and places:
//   target   a big shootable post 96 units ahead, in the line of fire (the hits land here);
//   near     two test monsters by the target (46 units to its side, and 36 behind and 30 to the side; edges inside the
//            64 splash radius);
//   far      one test monster 96 units to the side of the target (edge 88 away, outside the radius, in sight).
//   line     Railgun only: two test monsters in the line of fire, 40 and 64 units ahead of the player, so the rail
//            pierces both before it reaches the target (energysplash 01: each pierced monster splashes 20%).
// Each has a TID (target 1, near1 2, near2 3, far 4, line 5 and 6), which the perk's splash log names.
// The splash-only guns (the Railgun, the Laser Shotgun and the Plasma Shotgun Mk II) run only the "splash" set.
// Then it fires the gun a few times and logs every bit of damage and every projectile the player's gun spawned.

class EnTestTarget : Actor
{
	Default { Health 1000000; Radius 16; Height 56; +SHOOTABLE +SOLID +NOBLOOD +DONTTHRUST +NOGRAVITY }
	States { Spawn: PLAY A -1; Stop; }
}

class EnTestMonster : Actor
{
	Default { Monster; Health 1000000; Radius 8; Height 40; +NOBLOOD +DONTTHRUST -COUNTKILL }
	States { Spawn: TROO A -1; Stop; }
}

class EnTestBig : Actor
{
	Default { Monster; Health 1000000; Radius 20; Height 56; +NOBLOOD +DONTTHRUST -COUNTKILL }
	States { Spawn: TROO A -1; Stop; }
}

// Ends each tic after every other thinker (last statnum, made after DoomerfallEnergyBlaster so it runs after the tic's
// explosions): the playsim time of the tic from EnPerkTest.WorldTick, and the time from a stress volley's start to here.
class EnTestTicEnd : Thinker
{
	EnPerkTest h;
	int slot;
	bool real;
	override void Tick()
	{
		if (!h) return;
		double now = MSTimeF();
		if (real && now - h.tickStart > h.realMax[slot]) { h.realMax[slot] = now - h.tickStart; h.realMaxAt[slot] = h.realT; }
		// Tics where the gun fired or explosions went off: the perk's own work.
		bool work = h.realBlasts[slot] != h.blastsAt || h.realFired[slot] != h.firedAt;
		if (real && work && now - h.tickStart > h.realWorkMax[slot]) { h.realWorkMax[slot] = now - h.tickStart; h.realWorkAt[slot] = h.realT; }
		if (h.volleyOn) { h.VolleyDone(now - h.volleyAt); h.volleyOn = false; }
	}
}

class EnPerkTest : EventHandler
{
	Array<String> cfgs, guns;
	int step, gun, phase, wait, t, shots;
	Vector3 start;
	bool startSet;
	Actor target, near1, near2, far, line1, line2;
	Array<String> splashOnly;

	override void OnRegister()
	{
		static const String c[] = { "off", "dmg", "splash", "speed25", "speed", "burn25", "burn50", "burn75", "burn100", "stress", "real" };
		for (int i = 0; i < c.Size(); i++) cfgs.Push(c[i]);
		static const String g[] = { "PlasmaRifle", "BFG9000", "RLPlasmaRifle", "RLLaserRifle", "RLRailgun", "RLLaserShotgun", "RLPlasmaShotgunMkII" };
		for (int i = 0; i < g.Size(); i++) { class<Actor> kk = g[i]; if (kk) guns.Push(g[i]); }
		splashOnly.Push("RLRailgun"); splashOnly.Push("RLLaserShotgun"); splashOnly.Push("RLPlasmaShotgunMkII");
	}

	bool Arrived(String c)
	{
		int d = Actor.DD_SheetValue(173), s = Actor.DD_SheetValue(174), r = Actor.DD_SheetValue(175), v = Actor.DD_SheetValue(176);
		if (c == "off" && Actor.DD_SheetValue(2) == -1) return true;
		if (c == "off" && !(d == 0 && s == 0 && r == 0 && v == 0)) return false;
		if (c == "dmg") return d == 5000 && s == 0 && v == 0;
		if (c == "splash") return d == 0 && s == 2000 && r == 64 && v == 0;
		int b = Actor.DD_SheetValue(177), cv = Actor.DD_SheetValue(178), bb = Actor.DD_SheetValue(179), br = Actor.DD_SheetValue(180);
		bool noburn = b == 0 && cv == 0 && bb == 0 && br == 0;
		if (c == "off") return noburn;
		if (c == "speed25") return d == 0 && s == 0 && v == 1500 && noburn;
		if (c == "speed") return d == 0 && s == 0 && v == 6000 && noburn;
		bool plain = d == 0 && s == 0 && v == 0;
		if (c == "burn25") return plain && b == 5000 && cv == 0 && bb == 0;
		if (c == "burn50") return plain && b == 10000 && cv == 2000 && bb == 5000 && br == 85;
		if (c == "burn75") return plain && b == 12500 && cv == 4000 && bb == 5000 && br == 85;
		return plain && b == 15000 && cv == 4000 && bb == 10000 && br == 85; // burn100, stress
	}

	void Fill(PlayerInfo p, Weapon w)
	{
		if (w.AmmoType2) { p.mo.GiveInventory(w.AmmoType2, 1); let r = p.mo.FindInventory(w.AmmoType2); if (r) r.Amount = r.MaxAmount; }
		if (w.AmmoType1) { p.mo.GiveInventory(w.AmmoType1, 1); let m = p.mo.FindInventory(w.AmmoType1); if (m) m.Amount = max(m.MaxAmount, 1); }
	}

	String Who(Actor a)
	{
		if (!a) return "none";
		if (a == target) return "target";
		if (a == near1) return "near1";
		if (a == near2) return "near2";
		if (a == far) return "far";
		if (a == line1) return "line1";
		if (a == line2) return "line2";
		if (a.player) return "player";
		return a.GetClassName();
	}

	int realBlasts[2];
	override void WorldThingDamaged(WorldEvent e)
	{
		if (phase >= 21 && realPhase < 2 && e.Inflictor is "DoomerfallEnergyBurst") realBlasts[realPhase]++;
		if (phase < 3 || phase >= 10) return;
		Console.Printf("ENTEST dmg %s %d by %s flags %d", Who(e.Thing), e.Damage, e.Inflictor ? e.Inflictor.GetClassName() : 'None', e.DamageFlags);
	}

	override void WorldThingSpawned(WorldEvent e)
	{
		let a = e.Thing;
		PlayerInfo p = players[consoleplayer];
		if (phase >= 21 && realPhase < 2 && a && a.bMissile && a.target == p.mo && p.mo) realFired[realPhase]++; // the guns' own shots
		if (phase < 3 || phase >= 10 || !a || !a.bMissile || a.target != p.mo) return;
		let tag = DoomerfallShotTag.Of(a);
		Console.Printf("ENTEST missile %s vel %.3f speed %.3f default %.3f gen %d", a.GetClassName(), a.vel.Length(), a.Speed, a.default.Speed,
			tag ? tag.generation : -1);
	}

	override void WorldThingDestroyed(WorldEvent e)
	{
		let a = e.Thing;
		PlayerInfo p = players[consoleplayer];
		if (phase < 3 || phase >= 10 || !a || !a.default.bMissile || a.target != p.mo) return;
		Console.Printf("ENTEST gone %s at %.0f %.0f %.0f from player %.0f target at %.0f %.0f %.0f", a.GetClassName(), a.pos.x, a.pos.y, a.pos.z,
			a.Distance2D(p.mo), target ? target.pos.x : 0, target ? target.pos.y : 0, target ? target.pos.z : 0);
	}

	Actor Put(class<Actor> k, Vector3 pos)
	{
		let a = Actor.Spawn(k, pos);
		if (a) { a.angle = 180; Console.Printf("ENTEST put %s fits %d", k.GetClassName(), a.TestMobjLocation()); }
		return a;
	}

	void Clear()
	{
		if (target) target.Destroy();
		if (near1) near1.Destroy();
		if (near2) near2.Destroy();
		if (far) far.Destroy();
		if (line1) line1.Destroy();
		if (line2) line2.Destroy();
	}

	override void WorldTick()
	{
		tickStart = MSTimeF();
		PerkRuleFeed.Sync();
		PlayerInfo p = players[consoleplayer];
		let mo = p.mo;
		if (!mo || level.maptime < 20) return;
		p.cheats |= CF_BUDDHA;
		if (step > 0 && Actor.DD_SheetValue(2) != 1) step = cfgs.Size(); // no Daggerfall character: only "off" runs
		if (step >= cfgs.Size())
		{
			if (phase != 99) { phase = 99; Console.Printf("ENTEST done"); }
			return;
		}
		String c = cfgs[step];
		switch (phase)
		{
		case 0:
			if (gun >= guns.Size()) { gun = 0; step++; break; }
			if (c != "splash" && splashOnly.Find(guns[gun]) < splashOnly.Size()) { gun++; break; }
			Console.Printf("ENTEST want %s", c);
			phase = 1; wait = 0;
			break;
		case 1:
			if (Arrived(c)) { phase = c == "stress" ? 10 : c == "real" ? 20 : 2; wait = 0; }
			else if (++wait > 350) { Console.Printf("ENTEST timeout sheet %s", c); step++; phase = 0; }
			break;
		case 2:
		{
			class<Weapon> k = guns[gun];
			mo.GiveInventory(k, 1);
			let w = Weapon(mo.FindInventory(k));
			if (p.ReadyWeapon != w) { p.PendingWeapon = w; if (++wait > 400) { Console.Printf("ENTEST noselect %s", guns[gun]); gun++; phase = 0; } break; }
			if (!(p.WeaponState & WF_WEAPONREADY)) break;
			Fill(p, w);
			if (!startSet) { start = mo.pos; startSet = true; }
			mo.SetOrigin(start, false); mo.vel = (0, 0, 0); mo.angle = 0; mo.pitch = 0;
			if (c.Left(4) == "burn" && gun == 0 && tableFor != c) { tableFor = c; TableStart(mo); phase = 5; break; }
			target = Put("EnTestTarget", mo.Vec3Angle(96, 0)); // a wall about 135 units ahead of the E1M1 start stops balls
			near1 = Put("EnTestMonster", target.Vec3Offset(0, 46, 0));
			near2 = Put("EnTestMonster", target.Vec3Offset(36, 30, 0)); // behind and beside: a wall is 40 units south
			far = Put("EnTestMonster", target.Vec3Offset(0, 96, 0));
			target.ChangeTid(1); near1.ChangeTid(2); near2.ChangeTid(3); far.ChangeTid(4);
			if (guns[gun] == "RLRailgun")
			{
				line1 = Put("EnTestMonster", mo.Vec3Angle(40, 0)); line1.ChangeTid(5);
				line2 = Put("EnTestMonster", mo.Vec3Angle(64, 0)); line2.ChangeTid(6);
			}
			Console.Printf("ENTEST sight near1 %d near2 %d far %d", target.CheckSight(near1), target.CheckSight(near2), target.CheckSight(far));
			Console.Printf("ENTEST case %s %s slot=%d", c, guns[gun], DoomerfallWeaponCategory.SkillSlotOf(w));
			phase = 3; t = 0; shots = 0;
			break;
		}
		case 3: // a few shots
		{
			let w = p.ReadyWeapon;
			if (w) Fill(p, w);
			if (p.WeaponState & WF_WEAPONREADY)
			{
				if (shots >= (guns[gun] == "BFG9000" ? 1 : 4)) { phase = 4; t = 0; break; }
				mo.SetOrigin(start, false); mo.angle = 0; mo.pitch = 0;
				mo.FireWeapon(null); shots++;
				Console.Printf("ENTEST fire %d tic %d", shots, level.maptime);
			}
			else if (++t > 300) { Console.Printf("ENTEST nofire %s", guns[gun]); phase = 4; t = 0; }
			break;
		}
		case 4:
			if (++t < (c.Left(4) == "burn" ? 140 : 70)) break;
			Console.Printf("ENTEST end %s %s", c, guns[gun]);
			Clear();
			gun++; phase = 0;
			break;
		case 5: // the table's explosion went off at the end of the last tic
			TableEnd(c);
			phase = 2;
			break;
		default:
			if (phase >= 20 ? Real(p) : Stress(p)) { step++; phase = 0; }
			break;
		}
	}

	// Stress: 400 EnTestMonsters 20 units apart (each burst reaches over 100 of them), all burning 300. Then for 6 s,
	// a BFG-sized volley (40 direct hits of 200 on random pack members) every 35 tics, and one plasma-sized hit (40) every
	// 3 tics, through DoomerfallEnergyBurn.Hit with the burn100 rules: each hit converts and bursts. Logs the time each
	// volley takes and the longest gap between tics. Perk logging is turned off first (it is not part of normal play).
	Array<Actor> pack;
	double volleyAt;
	bool volleyOn;
	int volleyN, volleyTic;
	String tableFor;

	// A stress volley's time, from its first hit to the end of the tic (its explosions included).
	void VolleyDone(double took)
	{
		if (volleyN > 1) { maxVolley = max(maxVolley, took); Console.Printf("ENTEST stress volley tic %d hits %d ms %.3f burning %d", volleyTic, volleyN, took, Count()); }
		else maxSingle = max(maxSingle, took);
	}
	double lastTic, maxGap, maxVolley, maxSingle;
	int bursts;
	bool Stress(PlayerInfo p)
	{
		let mo = p.mo;
		double now = MSTimeF();
		if (phase == 10)
		{
			let log = CVar.FindCVar("dd_perklog");
			if (log) log.SetBool(false);
			mo.SetOrigin(start, false); mo.angle = 0;
			DoomerfallEnergyBlaster.Get(); // before the timer, so the timer ticks after the explosions
			if (!timer) { timer = new("EnTestTicEnd"); timer.ChangeStatNum(Thinker.MAX_STATNUM); timer.h = self; }
			LethalStart(mo);
			for (int i = 0; i < 400; i++)
			{
				let m = Actor.Spawn("EnTestMonster", mo.Vec3Offset(48 + (i % 20) * 20, ((i / 20) - 10) * 20, 0), NO_REPLACE);
				if (!m) continue;
				pack.Push(m);
				DoomerfallBurn.Apply(m, 300, mo);
			}
			Console.Printf("ENTEST stress pack %d burning %d", pack.Size(), Count());
			phase = 11; t = 0; lastTic = now;
			return false;
		}
		if (t == 0) LethalEnd();
		if (t > 5) maxGap = max(maxGap, now - lastTic);
		lastTic = now;
		t++;
		if (t <= 210)
		{
			int n = t % 35 == 0 ? 40 : t % 3 == 0 ? 1 : 0;
			if (n > 0) { volleyAt = MSTimeF(); volleyOn = true; volleyN = n; volleyTic = t; }
			for (int k = 0; k < n; k++)
			{
				let m = pack[Random[EnTest](0, pack.Size() - 1)];
				if (m && m.health > 0) { DoomerfallEnergyBurn.Hit(m, mo, n > 1 ? 200 : 40); bursts++; }
			}
			return false;
		}
		Console.Printf("ENTEST stress end hits %d max volley ms %.3f max single ms %.3f max tic gap ms %.1f burning %d",
			bursts, maxVolley, maxSingle, maxGap, Count());
		for (int i = 0; i < pack.Size(); i++) if (pack[i]) pack[i].Destroy();
		pack.Clear();
		return true;
	}

	// Real guns (owner, 2026-12-04: "a dense pack of burning enemies hit by a fast gun and by a BFG does not hitch"):
	// a 10 x 10 pack of Doom-sized monsters (radius 20, 42 units apart: as dense as they can stand), kept burning at
	// least 300 each (topped up every tic), with the burn100 rules. The player fires the stock Plasma Rifle at its full
	// rate for 3 s (a shot every 3 tics, as with fire held), then the BFG9000 twice. EnTestTicEnd times
	// each tic's playsim, from this handler's WorldTick to the end of the thinkers, and logs the longest per gun.
	Array<Actor> realPack;
	double tickStart;
	double realMax[2];
	int realPhase, realShots, realT;
	int realFired[2], realBurnMin[2], realMaxAt[2], realWorkAt[2], blastsAt, firedAt;
	double realWorkMax[2];
	EnTestTicEnd timer;
	bool Real(PlayerInfo p)
	{
		let mo = p.mo;
		if (phase == 20)
		{
			let log = CVar.FindCVar("dd_perklog");
			if (log) log.SetBool(false);
			mo.SetOrigin(start, false); mo.angle = 0; mo.pitch = 0;
			for (int i = 0; i < 100; i++)
			{
				let m = Actor.Spawn("EnTestBig", mo.Vec3Offset(84 + (i % 10) * 42, ((i / 10) - 4.5) * 42, 0), NO_REPLACE);
				if (!m) continue;
				realPack.Push(m);
				DoomerfallBurn.Apply(m, 300, mo);
			}
			timer.real = true;
			Console.Printf("ENTEST real pack %d burning %d", realPack.Size(), RealCount());
			phase = 21; realPhase = 0; realShots = 0; realT = 0;
			return false;
		}
		int g = realPhase;
		if (g >= 2)
		{
			Console.Printf("ENTEST real end plasma max tic ms %.3f bfg max tic ms %.3f burning %d", realMax[0], realMax[1], RealCount());
			for (int i = 0; i < realPack.Size(); i++) if (realPack[i]) realPack[i].Destroy();
			realPack.Clear();
			timer.Destroy();
			return true;
		}
		class<Weapon> k = g == 0 ? "PlasmaRifle" : "BFG9000";
		mo.GiveInventory(k, 1);
		let w = Weapon(mo.FindInventory(k));
		Fill(p, w);
		// Keep the whole pack burning: top every member up to 300 each tic, before any hit of the tic lands. Test
		// scaffolding, so the tic's timing starts after it.
		int burning = 0;
		for (int i = 0; i < realPack.Size(); i++)
		{
			let m = realPack[i];
			if (!m || m.health <= 0) continue;
			double pool = DoomerfallBurn.Pool(m);
			if (pool < 300) DoomerfallBurn.Apply(m, 300 - pool, mo);
			if (DoomerfallBurn.Burning(m)) burning++;
		}
		tickStart = MSTimeF();
		blastsAt = realBlasts[g]; firedAt = realFired[g];
		if (p.ReadyWeapon != w) { p.PendingWeapon = w; return false; }
		timer.slot = g;
		realT++;
		realBurnMin[g] = realT == 1 ? burning : min(realBurnMin[g], burning);
		mo.SetOrigin(start, false); mo.angle = 0; mo.pitch = 0;
		if (g == 0)
		{
			// The Plasma Rifle as if fire were held: its Fire state (3 tics, then A_ReFire) restarts every 3 tics for 3 s,
			// its real rate of fire.
			if (realT <= 105 && (realT - 1) % 3 == 0)
			{
				if (p.WeaponState & WF_WEAPONREADY) mo.FireWeapon(null);
				else p.SetPsprite(PSP_WEAPON, w.FindState("Fire"));
			}
		}
		else if (realShots < 2 && (p.WeaponState & WF_WEAPONREADY))
		{
			mo.FireWeapon(null);
			realShots++;
		}
		if (realT > (g == 0 ? 140 : 200))
		{
			Console.Printf("ENTEST real %s shots %d explosion hits %d max tic ms %.3f burning min %d of %d work tic max ms %.3f at %d any tic max at %d", k.GetClassName(), realFired[g],
				realBlasts[g], realMax[g], realBurnMin[g], realPack.Size(), realWorkMax[g], realWorkAt[g], realMaxAt[g]);
			realPhase++; realShots = 0; realT = 0;
		}
		return false;
	}

	int RealCount()
	{
		int n = 0;
		for (int i = 0; i < realPack.Size(); i++) if (realPack[i] && DoomerfallBurn.Burning(realPack[i])) n++;
		return n;
	}

	// A direct hit that kills a burning enemy still converts and, at 100, explodes. Engine order on a lethal hit: health
	// is already <= 0, before Die, and the burn record still exists when WorldThingDamaged (and so Hit) runs; here health
	// is set to that state and Hit is called directly. The explosion goes off at the end of the tic; LethalEnd looks.
	Actor lethalV, lethalN1, lethalN2;
	void LethalStart(Actor mo)
	{
		lethalV = Actor.Spawn("EnTestMonster", mo.Vec3Angle(96, 0), NO_REPLACE);
		lethalN1 = Actor.Spawn("EnTestMonster", lethalV.Vec3Offset(0, 46, 0), NO_REPLACE);
		lethalN2 = Actor.Spawn("EnTestMonster", lethalV.Vec3Offset(36, 30, 0), NO_REPLACE);
		DoomerfallBurn.Apply(lethalV, 100, mo);
		lethalV.health = -10;
		Console.Printf("ENTEST lethal victim health %d pool %.2f", lethalV.health, DoomerfallBurn.Pool(lethalV));
		DoomerfallEnergyBurn.Hit(lethalV, mo, 50);
	}

	void LethalEnd()
	{
		Console.Printf("ENTEST lethal neighbours burning %d of 2 (pools %.2f %.2f) victim pool %.2f", int(DoomerfallBurn.Burning(lethalN1)) + int(DoomerfallBurn.Burning(lethalN2)),
			DoomerfallBurn.Pool(lethalN1), DoomerfallBurn.Pool(lethalN2), DoomerfallBurn.Pool(lethalV));
		lethalN1.Destroy(); lethalN2.Destroy(); lethalV.Destroy();
	}

	// The perk table on known numbers (owner, 2026-12-04): a victim burning 100, a neighbour 46 units away, one 96 away
	// (edge 88: outside the 85 explosion) and the player 96 away. One direct hit of 0 damage (so it adds no burn of its
	// own) through DoomerfallEnergyBurn.Hit with the set's rules; after the explosion (end of that tic) TableEnd logs
	// what each lost and its burn pool.
	Actor tabV, tabN, tabF;
	int tabVh, tabNh, tabFh, tabPh;
	void TableStart(Actor mo)
	{
		tabV = Actor.Spawn("EnTestMonster", mo.Vec3Angle(96, 0), NO_REPLACE);
		tabN = Actor.Spawn("EnTestMonster", tabV.Vec3Offset(0, 46, 0), NO_REPLACE);
		tabF = Actor.Spawn("EnTestMonster", tabV.Vec3Offset(0, 96, 0), NO_REPLACE);
		DoomerfallBurn.Apply(tabV, 100, mo);
		tabVh = tabV.health; tabNh = tabN.health; tabFh = tabF.health; tabPh = mo.health;
		DoomerfallEnergyBurn.Hit(tabV, mo, 0);
	}

	void TableEnd(String c)
	{
		let mo = players[consoleplayer].mo;
		Console.Printf("ENTEST table %s victim lost %d pool %.3f neighbour lost %d pool %.3f far lost %d pool %.3f player lost %d",
			c, tabVh - tabV.health, DoomerfallBurn.Pool(tabV), tabNh - tabN.health, DoomerfallBurn.Pool(tabN), tabFh - tabF.health,
			DoomerfallBurn.Pool(tabF), tabPh - mo.health);
		tabV.Destroy(); tabN.Destroy(); tabF.Destroy();
	}

	int Count()
	{
		int n = 0;
		for (int i = 0; i < pack.Size(); i++) if (pack[i] && DoomerfallBurn.Burning(pack[i])) n++;
		return n;
	}
}

// Daggerfall sends the character sheet and Doom applies the rules (DoomerfallRules.zs), so a real character's perk rules
// come from its skill. This test's fake Daggerfall instead writes a hand-picked rule set in the sheet's reserved perk
// slots (155-180, in DoomerfallRules order); this hands that set to Doom's rules each tic, before the playsim uses them.
class PerkRuleFeed play
{
	static void Sync()
	{
		let r = DoomerfallRules(StaticEventHandler.Find("DoomerfallRules"));
		if (!r) return;
		r.testRules = Actor.DD_SheetValue(2) == 1; // no Daggerfall character: the rules read off, as in a real game
		for (int i = 0; i < DoomerfallRules.RuleCount; i++) r.testRule[i] = max(0, Actor.DD_SheetValue(155 + i));
	}
}
