version "4.10"

// Paired test harness for the Rifles perks (tools/rifles/rifle_perks.py). Not part of the game. Daggerfall's real
// character sheet is live; only the Rifles skill is substituted, through dd_ruletest: each case sets the Rifles rules to
// DoomerfallRules.Compute(rule, skill). Each case fires two shots at a row of four still monsters and empties a reload.
// Then: a walking monster before and after cripple, and the stock Pistol on a crippled monster.

class RPTarget : Actor
{
	Default
	{
		Monster;
		Health 20000;
		Radius 16;
		Height 56;
		+NOBLOOD
		+DONTTHRUST
		+NOGRAVITY
	}
	States { Spawn: PLAY A -1; Stop; }
}

// Its state loop stands for A_Chase: one call per 4 tics.
class RPWalker : RPTarget
{
	int calls;
	Default { Health 1500; PainChance 0; }
	States { Spawn: PLAY A 4 { invoker.calls++; } Loop; }
}

class RiflePerks : EventHandler
{
	Array<String> guns;
	Array<int> skills;
	int c, phase, t, wait, before, readyFor, startCalls;
	Array<Actor> row;
	Array<int> hp;
	Weapon gun;
	Vector3 home;

	override void OnRegister()
	{
		guns.Push("DoomerfallBoltActionRifle");
		guns.Push("RLSniperRifle");
		guns.Push("RLMarksmanRifle");
		guns.Push("RLAntiMaterielRifle");
		guns.Push("RLGaussRifle");
		static const int s[] = { 0, 25, 50, 75, 100 };
		for (int i = 0; i < s.Size(); i++) skills.Push(s[i]);
	}

	void SetSkill(int skill)
	{
		let r = DoomerfallRules(StaticEventHandler.Find("DoomerfallRules"));
		r.testRules = true;
		for (int i = 0; i < DoomerfallRules.RuleCount; i++)
			r.testRule[i] = i >= DoomerfallRules.RifleDamageBp ? DoomerfallRules.Compute(i, skill) : 0;
	}

	int AmmoNow(PlayerPawn mo) { return gun && gun.AmmoType1 ? mo.CountInv(gun.AmmoType1) : 0; }

	void Fill(PlayerPawn mo)
	{
		if (gun.AmmoType2) { mo.GiveInventory(gun.AmmoType2, 1); mo.FindInventory(gun.AmmoType2).Amount = 200; }
		mo.GiveInventory(gun.AmmoType1, 1);
		let m = mo.FindInventory(gun.AmmoType1);
		m.Amount = gun.AmmoType2 ? m.MaxAmount : 200;
	}

	void Take(PlayerPawn mo, PlayerInfo p, String name)
	{
		class<Weapon> k = name;
		if (!mo.FindInventory(k)) mo.GiveInventory(k, 1);
		gun = Weapon(mo.FindInventory(k));
		Fill(mo);
		p.PendingWeapon = gun;
	}

	bool Ready(PlayerInfo p) { return p.ReadyWeapon == gun && (p.WeaponState & WF_WEAPONREADY); }

	void Trigger(PlayerInfo p, bool down)
	{
		if (down) { p.cmd.buttons |= BT_ATTACK; p.mo.CheckWeaponFire(); }
		else p.cmd.buttons &= ~BT_ATTACK;
	}

	void MakeRow(int n, class<Actor> type)
	{
		Clear();
		for (int i = 0; i < n; i++)
		{
			let a = Actor.Spawn(type, home + (0, 80 + 50 * i, 0));
			row.Push(a);
			hp.Push(a.health);
		}
	}

	void Clear()
	{
		for (int i = 0; i < row.Size(); i++) if (row[i]) row[i].Destroy();
		row.Clear();
		hp.Clear();
	}

	// Per monster: health lost since the last report / its cripple.
	String Report()
	{
		String s = "";
		for (int i = 0; i < row.Size(); i++)
		{
			let cr = DoomerfallCripple(row[i].FindInventory("DoomerfallCripple"));
			s.AppendFormat(" %d/%.3f", hp[i] - row[i].health, cr ? cr.amountCripple : 0.);
			hp[i] = row[i].health;
		}
		return s;
	}

	override void WorldTick()
	{
		let p = players[consoleplayer];
		let mo = p.mo;
		if (!mo || level.maptime < 35 || !DoomerfallRules.HasCharacter()) return;
		if (phase == 0) { home = mo.pos; phase = 1; Console.Printf("RIFLET start agility=%d luck=%d", Actor.DD_SheetStat(3), Actor.DD_SheetStat(7)); }
		mo.SetOrigin(home, false);
		mo.vel = (0, 0, 0);
		mo.angle = 90;
		mo.pitch = 0;
		mo.health = p.health = 100;
		p.cheats |= CF_GODMODE; // E1M1's monsters must not kill the player mid-test (Daggerfall's hit points are real)
		switch (phase)
		{
		case 1: // next case
			if (c >= guns.Size() * skills.Size()) { phase = 20; break; }
			if (!(class<Weapon>)(guns[c / skills.Size()])) { Console.Printf("RIFLET absent %s", guns[c / skills.Size()]); c++; break; }
			SetSkill(skills[c % skills.Size()]);
			Take(mo, p, guns[c / skills.Size()]);
			wait = 0; readyFor = 0; phase = 2;
			break;
		case 2: // ready, and the pool refilled
			readyFor = Ready(p) ? readyFor + 1 : 0;
			if (readyFor < 80 && ++wait < 500) break;
			Console.Printf("RIFLET case %s %d slot=%d ready=%d", guns[c / skills.Size()], skills[c % skills.Size()], DoomerfallWeaponCategory.SkillSlotOf(gun), Ready(p));
			MakeRow(4, "RPTarget");
			before = AmmoNow(mo); t = 0; wait = 0; phase = 3;
			break;
		case 3: // first shot
		case 5: // second shot, as soon as the gun is ready again
			if (phase == 5 && t == 0 && !Ready(p) && ++wait < 300) break;
			if (t == 0) before = AmmoNow(mo);
			Trigger(p, AmmoNow(mo) == before && t < 30);
			if (++t >= 50)
			{
				Trigger(p, false);
				Console.Printf("RIFLET shot %d%s used=%d", phase == 3 ? 1 : 2, Report(), before - AmmoNow(mo));
				t = 0; wait = 0; phase = phase == 3 ? 5 : 7;
			}
			break;
		case 7: // reload from empty: tics from the pull until ready again
			if (t == 0)
			{
				if (!Ready(p) && ++wait < 300) break;
				Clear();
				if (!gun.AmmoType2) { phase = 9; break; }
				mo.FindInventory(gun.AmmoType1).Amount = 0;
			}
			Trigger(p, t < 2);
			t++;
			if ((t > 3 && Ready(p) && AmmoNow(mo) > 0) || t > 500)
			{
				Console.Printf("RIFLET reload tics=%d", t);
				phase = 9;
			}
			break;
		case 9:
			Clear(); c++; phase = 1;
			break;
		case 20: // a walking monster, uncrippled
			SetSkill(100);
			Take(mo, p, "DoomerfallBoltActionRifle");
			MakeRow(1, "RPWalker");
			startCalls = RPWalker(row[0]).calls; t = 0; wait = 0; phase = 21;
			break;
		case 21:
			if (++t < 280) break;
			Console.Printf("RIFLET walk before calls=%d in 280 tics", RPWalker(row[0]).calls - startCalls);
			t = 0; phase = 22;
			break;
		case 22: // shoot it
			Trigger(p, (t % 20) < 2 && t < 60);
			if (++t < 80) break;
			Console.Printf("RIFLET walk shot%s", Report());
			startCalls = RPWalker(row[0]).calls; t = 0; phase = 23;
			break;
		case 23:
			if (++t < 280) break;
			Console.Printf("RIFLET walk after calls=%d in 280 tics%s", RPWalker(row[0]).calls - startCalls, Report());
			Take(mo, p, "Pistol");
			wait = 0; t = 0; phase = 24;
			break;
		case 24: // another gun on the crippled monster
			if (t == 0 && !Ready(p) && ++wait < 300) break;
			if (t == 0) before = AmmoNow(mo);
			Trigger(p, AmmoNow(mo) == before && t < 30);
			if (++t < 40) break;
			Console.Printf("RIFLET other gun %s on crippled%s", p.ReadyWeapon.GetClassName(), Report());
			Clear(); phase = 99; Console.Printf("RIFLET done");
			break;
		}
	}
}
