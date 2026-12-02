version "4.10"

// Monster damage-per-second test (work/notes/20261201-175000.md). Loaded only by tools/monsterdps/run_dps.py.
// One monster at a time stands about 10 m (300 units) from a player who faces it and strafes left and right
// erratically, at most 1 s in one direction. A run ends when the player has taken 500 damage or the time cap
// passes. The player never dies (its health is kept high) so runs follow each other without a map restart.

class DPSTestPlayer : DoomPlayer
{
	override void PlayerThink()
	{
		let h = DPSTestHandler(EventHandler.Find('DPSTestHandler'));
		if (h) h.Drive(self);
		Super.PlayerThink();
	}
}

class DPSTestHandler : EventHandler
{
	const START_DIST = 300;     // 10 m at 30 units per metre
	const KEEP_HEALTH = 1000000;
	const SIDE_RUN = 10240;     // running strafe (0x28 << 8), as the keyboard sends it
	const SETTLE_TICS = 2;
	const KEEP_DIST = 360;      // 12 m
	const FORWARD_WALK = 6400;  // walking forward (0x19 << 8)

	Array<String> classes;
	int runs, maxTics, target;
	int idx, run, tic, phase;   // phase 0 = start next run, 1 = running, 2 = done
	int dmg, hits, endTic;
	// Projectiles (monsterdps 02): every missile spawned during a run (the test player never shoots). psheet sums
	// their sheet damage (what each would deal on a direct hit); pdmg is what the player took from any of them,
	// direct or splash. run_dps.py floors pdmg at 10% of the sheet per monster (owner, 2026-12-01).
	// A damage function would draw random numbers if evaluated during a run, shifting every later roll of the
	// seeded game, so those shots are only counted per class (fcls/fn) and their mean is found after all runs.
	int pdmg;
	double psheet;
	Array<String> fcls, allFunc;
	Array<int> fn;
	Array<String> shotCls;      // per monster, summed over its runs: projectile class, count, sheet, landed
	Array<int> shotN, shotLanded;
	Array<double> shotSheet;
	int strafeDir, strafeLeft;
	Actor mon;
	int startMs, monStartMs;
	bool stand;

	override void WorldLoaded(WorldEvent e)
	{
		CVar.FindCVar('dpstest_list').GetString().Split(classes, ",", TOK_SKIPEMPTY);
		runs = CVar.FindCVar('dpstest_runs').GetInt();
		maxTics = CVar.FindCVar('dpstest_maxtics').GetInt();
		target = CVar.FindCVar('dpstest_target').GetInt();
		stand = CVar.FindCVar('dpstest_stand').GetBool();
		let ts = CVar.FindCVar('i_timescale');
		Console.Printf("DPSTEST begin classes=%d runs=%d maxtics=%d target=%d stand=%d timescale=%.2f", classes.Size(), runs, maxTics, target, stand,
			ts ? ts.GetFloat() : -1);
		startMs = MSTime();
	}

	PlayerPawn Pawn() { return players[consoleplayer].mo; }

	void Cleanup()
	{
		let pmo = Pawn();
		Array<Actor> doomed;
		let it = ThinkerIterator.Create('Actor');
		Actor a;
		while (a = Actor(it.Next()))
		{
			if (a == pmo || a.player) continue;
			let inv = Inventory(a);
			if (inv && inv.owner) continue;
			doomed.Push(a);
		}
		for (int i = 0; i < doomed.Size(); i++) if (doomed[i]) doomed[i].Destroy();
		mon = null;
	}

	void StartRun()
	{
		Cleanup();
		let pmo = Pawn();
		pmo.SetOrigin((0, 0, 0), false);
		pmo.Vel = (0, 0, 0);
		pmo.A_SetHealth(KEEP_HEALTH);
		pmo.player.health = KEEP_HEALTH;
		pmo.angle = 0;
		Class<Actor> cls = classes[idx];
		if (!cls)
		{
			Console.Printf("DPSTEST missing cls=%s", classes[idx]);
			idx++; run = 0;
			return;
		}
		mon = Actor.Spawn(cls, (START_DIST, 0, 0));
		if (!mon)
		{
			Console.Printf("DPSTEST nospawn cls=%s", classes[idx]);
			idx++; run = 0;
			return;
		}
		mon.angle = 180;
		mon.target = pmo;
		mon.LastHeard = pmo;
		if (mon.SeeState) mon.SetState(mon.SeeState);
		dmg = 0; hits = 0; tic = 0; endTic = -1;
		pdmg = 0; psheet = 0; fcls.Clear(); fn.Clear();
		strafeDir = 1; strafeLeft = 0;
		if (run == 0)
		{
			monStartMs = MSTime();
			shotCls.Clear(); shotN.Clear(); shotLanded.Clear(); shotSheet.Clear();
		}
		phase = 1;
	}

	void EndRun()
	{
		int t = endTic >= 0 ? endTic : tic;
		double secs = t / 35.0;
		String fs = "-";
		for (int i = 0; i < fcls.Size(); i++) fs = (i ? fs .. "," : "") .. String.Format("%s:%d", fcls[i], fn[i]);
		Console.Printf("DPSTEST result cls=%s run=%d dmg=%d hits=%d tics=%d dps=%.2f capped=%d dist=%d monhp=%d pdmg=%d psheet=%.1f fshots=%s",
			classes[idx], run, dmg, hits, t, secs > 0 ? dmg / secs : 0, endTic < 0 ? 1 : 0, mon ? int(mon.Distance2D(Pawn())) : -1,
			mon ? mon.health : -1, pdmg, psheet, fs);
		run++;
		if (run >= runs)
		{
			for (int i = 0; i < shotCls.Size(); i++)
				Console.Printf("DPSTEST shots cls=%s proj=%s n=%d sheet=%.1f landed=%d", classes[idx], shotCls[i], shotN[i], shotSheet[i], shotLanded[i]);
			Console.Printf("DPSTEST monster cls=%s realms=%d", classes[idx], MSTime() - monStartMs);
			idx++; run = 0;
		}
		phase = 0;
	}

	override void WorldThingDamaged(WorldEvent e)
	{
		if (phase != 1 || !e.Thing || !e.Thing.player || tic < SETTLE_TICS) return;
		dmg += e.Damage;
		hits++;
		if (dmg >= target && endTic < 0) endTic = tic;
		if (!e.Inflictor) return;
		// The inflictor is a projectile when its class was spawned as a missile in this monster's runs. A class match
		// still holds after the missile exploded (which clears MISSILE), so its splash counts too.
		int c = shotCls.Find(e.Inflictor.GetClassName());
		if (c == shotCls.Size()) return;
		shotLanded[c] += e.Damage;
		pdmg += e.Damage;
	}

	int ShotIndex(String cn)
	{
		int i = shotCls.Find(cn);
		if (i == shotCls.Size()) { shotCls.Push(cn); shotN.Push(0); shotLanded.Push(0); shotSheet.Push(0); }
		return i;
	}

	// Sheet damage of one projectile: its listed damage on a direct hit. Plain `Damage N` rolls N x 1d8 (N x 1d4
	// with STRIFEDAMAGE), so the mean is used and no random number is drawn. Splash (A_Explode) is not on the sheet;
	// it still counts as landed. A damage function (Damage < 0 here) is averaged later, in FuncSheets.
	override void WorldThingSpawned(WorldEvent e)
	{
		let a = e.Thing;
		if (phase != 1 || !a || !a.bMISSILE || a.player) return;
		String cn = a.GetClassName();
		int i = ShotIndex(cn);
		shotN[i]++;
		if (a.Damage >= 0)
		{
			double s = a.Damage * (a.bSTRIFEDAMAGE ? 2.5 : 4.5);
			psheet += s;
			shotSheet[i] += s;
			return;
		}
		int f = fcls.Find(cn);
		if (f == fcls.Size()) { fcls.Push(cn); fn.Push(0); }
		fn[f]++;
		if (allFunc.Find(cn) == allFunc.Size()) allFunc.Push(cn);
	}

	// After all runs: the mean of each damage function seen, over 200 evaluations of one spawned copy.
	void FuncSheets()
	{
		for (int i = 0; i < allFunc.Size(); i++)
		{
			Class<Actor> cls = allFunc[i];
			let a = cls ? Actor.Spawn(cls, (-4000, -4000, 512)) : null;
			if (!a) { Console.Printf("DPSTEST sheet proj=%s mean=0 n=0", allFunc[i]); continue; }
			double sum = 0;
			for (int k = 0; k < 200; k++) sum += a.GetMissileDamage(0, 1);
			Console.Printf("DPSTEST sheet proj=%s mean=%.3f n=200", allFunc[i], sum / 200);
			a.Destroy();
		}
	}

	override void WorldTick()
	{
		if (phase == 2) return;
		if (phase == 0)
		{
			if (idx >= classes.Size())
			{
				Cleanup();
				FuncSheets();
				Console.Printf("DPSTEST done realms=%d", MSTime() - startMs);
				phase = 2;
				return;
			}
			StartRun();
			return;
		}
		let pmo = Pawn();
		pmo.A_SetHealth(KEEP_HEALTH);
		pmo.player.health = KEEP_HEALTH;
		tic++;
		if (endTic >= 0 || tic >= maxTics) EndRun();
	}

	// Called from the test player's PlayerThink: face the monster and strafe erratically, at most 35 tics one way.
	void Drive(PlayerPawn pmo)
	{
		let p = pmo.player;
		p.cmd.forwardmove = 0;
		p.cmd.sidemove = 0;
		p.cmd.yaw = 0;
		p.cmd.buttons = 0;
		if (phase != 1) return;
		if (mon) pmo.angle = pmo.AngleTo(mon);
		if (stand) return;   // stand mode: face the monster and do not move (melee-only monsters never reach a strafer)
		if (strafeLeft <= 0)
		{
			// Always turn back, so no stretch in one direction exceeds 1 s; the length is what is erratic.
			strafeDir = -strafeDir;
			strafeLeft = random[DPSStrafe](4, 35);
		}
		strafeLeft--;
		p.cmd.sidemove = strafeDir * SIDE_RUN;
		// Strafing along the facing line spirals outward, so walk back in when past 12 m. Never back away, so
		// melee monsters can still close in.
		if (mon && pmo.Distance2D(mon) > KEEP_DIST) p.cmd.forwardmove = FORWARD_WALK;
	}
}

// Game time faster than real time. +i_timescale on the command line is stored before cvar callbacks are enabled,
// and i_timescale's callback is NOINITCALL, so it never takes effect that way; ZScript may change engine cvars only
// from menu code. So the handler opens this menu once, whose Drawer sets i_timescale (running its callback) and closes.
class DPSFastMenu : GenericMenu
{
	override void Drawer()
	{
		double want = CVar.FindCVar('dpstest_timescale').GetFloat();
		let ts = CVar.FindCVar('i_timescale');
		if (want != 1 && ts) ts.SetFloat(want);
		Close();
	}
}

class DPSFastStarter : StaticEventHandler
{
	ui bool done;

	override void UiTick()
	{
		if (done || gamestate != GS_LEVEL) return;
		done = true;
		Menu.SetMenu('DPSFastMenu');
	}
}
