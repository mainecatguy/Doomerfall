// Test hook for Doomerfall's rifles (DoomerfallCommonRifles.zs, and modcompat's DoomerfallHeavyRifle when Schism is
// loaded). tools/rifles/run_rifles_test.py runs it with +set dd_rifles_test 1 and checks the "RIFLESTEST" lines.
// For each gun (and DRLA's Battle Rifle when DRLA is loaded, for the DPS comparison) it gives the gun with an empty
// magazine and 200 bullets, puts a large still target 256 units ahead, and drives the gun's own states: Reload once,
// then Fire every time the gun is back in Ready, through two magazines and their reloads. A script cannot press
// buttons, so the states are entered directly; the gun's frames still fire, take ammo and reload as in play.
// It logs every hit, each shot's magazine and reserve, and a summary with the cycle length in tics.
class DoomerfallRiflesTest : StaticEventHandler
{
	const Magazines = 2;
	int mode, gunIndex, phase, wait, startTic, shots, hits, damage, minHit, maxHit, reloads, lastMag;
	bool finished;
	Array<String> guns;
	Actor target;

	override void WorldLoaded(WorldEvent e)
	{
		let flag = CVar.FindCVar("dd_rifles_test");
		mode = flag ? flag.GetInt() : 0;
		if (mode == 0 || finished) { mode = 0; return; }
		static const String all[] = { "DoomerfallBoltActionRifle", "DoomerfallInfantryRifle", "DoomerfallLeverActionRifle",
			"DoomerfallHuntingRifle", "DoomerfallHeavyRifle", "RLBattleRifle" };
		for (int i = 0; i < all.Size(); i++)
		{
			class<Weapon> c = all[i];
			if (c) guns.Push(all[i]);
			else Console.Printf("RIFLESTEST absent %s", all[i]);
		}
		wait = 20;
	}

	override void WorldThingDamaged(WorldEvent e)
	{
		if (mode == 0 || !target || e.Thing != target || phase != 2) return;
		hits++;
		damage += e.Damage;
		minHit = min(minHit, e.Damage);
		maxHit = max(maxHit, e.Damage);
		Console.Printf("RIFLESTEST hit gun=%s damage=%d tic=%d", guns[gunIndex], e.Damage, level.maptime);
	}

	bool InState(PlayerInfo p, Weapon w, StateLabel label)
	{
		let psp = p.FindPSprite(PSP_WEAPON);
		State s = w.FindState(label);
		return psp && psp.CurState && s && psp.CurState.InStateSequence(s);
	}

	override void WorldTick()
	{
		if (mode == 0 || finished) return;
		let p = players[consoleplayer];
		let mo = p.mo;
		if (!mo) return;
		if (wait > 0) { wait--; return; }
		if (gunIndex >= guns.Size())
		{
			finished = true;
			Console.Printf("RIFLESTEST done");
			return;
		}
		String name = guns[gunIndex];
		if (phase == 0) // Give the gun, empty magazine, 300 bullets; place the target.
		{
			class<Weapon> c = name;
			mo.GiveInventory(c, 1);
			let w = Weapon(mo.FindInventory(c));
			if (!w) { Console.Printf("RIFLESTEST fail gun=%s not given", name); gunIndex++; return; }
			if (w.AmmoType1) mo.TakeInventory(w.AmmoType1, 1000);
			mo.SetInventory("Clip", 200);
			p.PendingWeapon = w;
			mo.A_SetPitch(0);
			if (!target)
			{
				Vector3 at = mo.Vec3Angle(256, mo.angle);
				target = Actor.Spawn("DoomerfallRiflesTestTarget", (at.xy, mo.floorz));
			}
			if (target) target.health = 1000000;
			shots = hits = damage = reloads = maxHit = 0;
			minHit = 1 << 30;
			phase = 1;
			return;
		}
		let w = p.ReadyWeapon;
		if (!w || w.GetClassName() != name || p.PendingWeapon != WP_NOCHANGE) return;
		if (phase == 1) // Raised: load the first magazine.
		{
			if (!InState(p, w, 'Ready')) return;
			p.SetPSprite(PSP_WEAPON, w.FindState("Reload"));
			phase = 3;
			return;
		}
		if (phase == 3) // Wait for the first reload to finish.
		{
			if (!InState(p, w, 'Ready')) return;
			lastMag = mo.CountInv(w.AmmoType1);
			Console.Printf("RIFLESTEST loaded gun=%s mag=%d reserve=%d slot=%d rifle=%d", name, lastMag, mo.CountInv("Clip"),
				DoomerfallWeaponCategory.SkillSlotOf(w), DoomerfallRifleTag.IsRifle(w));
			startTic = level.maptime;
			phase = 2;
		}
		// phase 2: fire whenever the gun is back in Ready; an empty magazine makes Fire reload.
		int mag = mo.CountInv(w.AmmoType1);
		if (mag != lastMag)
		{
			Console.Printf("RIFLESTEST mag gun=%s mag=%d reserve=%d tic=%d", name, mag, mo.CountInv("Clip"), level.maptime);
			if (lastMag == 0 && mag > 0) reloads++; // A tube rifle loads one round at a time.
			lastMag = mag;
		}
		if (!InState(p, w, 'Ready')) return;
		if (reloads >= Magazines)
		{
			int cycle = level.maptime - startTic;
			Console.Printf("RIFLESTEST summary gun=%s shots=%d hits=%d damage=%d min=%d max=%d cycle=%d reserve=%d per100tics=%.1f",
				name, shots, hits, damage, minHit, maxHit, cycle, mo.CountInv("Clip"), cycle > 0 ? 100.0 * damage / cycle : 0.0);
			mo.TakeInventory(name, 1);
			gunIndex++;
			phase = 0;
			wait = 5;
			return;
		}
		if (mag > 0) shots++;
		p.SetPSprite(PSP_WEAPON, w.FindState("Fire"));
	}
}

// The test's still target: shootable, never moves or fights, big enough that every spread shot at 256 units hits.
class DoomerfallRiflesTestTarget : Actor
{
	Default
	{
		Health 1000000;
		Radius 64;
		Height 120;
		Mass 100000;
		+SHOOTABLE
		+SOLID
		+NOBLOOD
		+DONTTHRUST
		+NODAMAGETHRUST
	}
	States
	{
	Spawn:
		PLAY A -1;
		Stop;
	}
}
