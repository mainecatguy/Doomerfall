version "4.14"

// Test only: gizmo kits in a paired run (tools/gizmos/paired.py). A static handler, so it is not in any save and lives
// across maps. Daggerfall runs with -dfdoomitemstest, so it uses each taken kit from its inventory at once (the real
// UseFromDaggerfall path), which sets the machine down in front of the player. Modes (@MODE@):
//   0 take:    town start -> Privateer's Hold (regenerated, with its seeded kits) by the town door. Stands on each map
//              kit, looks down and presses Use (the real Use check); Daggerfall takes it and uses it; Doom places the
//              anchor and its DRLA X machine. Leaves to town, comes back, checks; autosave inside; leaves; autosave in town.
//   1 loadin:  loads the inside autosave, checks; leaves, comes back, checks.
//   2 loadout: loads the town autosave in a new launch, enters (rebuilt from Daggerfall's record alone), checks.
// Checks: every kit spot is empty, and every set-down machine stands where it was put, once, with its machine.
// Prints PGCASE lines, PGKIT/PGANCHOR spots for the runner, and "PGDONE".

class PGHarness : StaticEventHandler
{
	static const double DOORDATA[] = { @DOOR@ };
	static const double KITSPOTS[] = { @KITSPOTS@ };		// x, y per kit (load modes)
	static const double ANCHORSPOTS[] = { @ANCHORSPOTS@ };	// x, y per set-down machine (load modes)
	static const double ARRIVALSPOT[] = { @ARRIVAL@ };		// x, y, z, angle inside (load modes)
	const MODE = @MODE@;

	int phase, timer, passed, failed, insideFor, kitIndex;
	bool loaded;
	vector3 arrival;
	double arrivalAngle;
	Array<double> kitX, kitY, anchorX, anchorY;
	Array<String> kitClass;

	override void OnRegister()
	{
		if (MODE == 0) return;
		for (int i = 0; i + 1 < KITSPOTS.Size(); i += 2) { kitX.Push(KITSPOTS[i]); kitY.Push(KITSPOTS[i + 1]); }
		for (int i = 0; i + 1 < ANCHORSPOTS.Size(); i += 2) { anchorX.Push(ANCHORSPOTS[i]); anchorY.Push(ANCHORSPOTS[i + 1]); }
		if (ARRIVALSPOT.Size() >= 4) { arrival = (ARRIVALSPOT[0], ARRIVALSPOT[1], ARRIVALSPOT[2]); arrivalAngle = ARRIVALSPOT[3]; }
	}

	override void WorldLoaded(WorldEvent e)
	{
		if (e.IsSaveGame && MODE != 0 && !loaded)
		{
			loaded = true;
			phase = 1;
			timer = 0;
			Console.Printf("PGLOADED map %s", level.MapName);
		}
	}

	void Report(bool ok, String what)
	{
		if (ok) passed++; else failed++;
		Console.Printf("PGCASE %s %s", ok ? "pass" : "FAIL", what);
	}

	void Finish()
	{
		Console.Printf("PGRESULT passed=%d failed=%d", passed, failed);
		Console.Printf("PGDONE %s", failed == 0 ? "passed" : "failed");
		phase = 99;
	}

	static bool Inside() { return level.MapName.Left(3) ~== "DDS" || level.MapName ~== "MAP01"; }

	void RemoveMonsters()
	{
		Actor mo;
		let it = ThinkerIterator.Create("Actor");
		while (mo = Actor(it.Next()))
			if (mo.bISMONSTER && !mo.player) mo.Destroy();
	}

	static int CountClass(class<Actor> cls, double x, double y, double within)
	{
		int n = 0;
		let it = ThinkerIterator.Create(cls);
		Actor mo;
		while (mo = Actor(it.Next()))
			if (!(mo is "Inventory") || !Inventory(mo).Owner)
				if (within <= 0 || (mo.pos.xy - (x, y)).Length() < within) n++;
		return n;
	}

	static Inventory KitAt(double x, double y)
	{
		let it = ThinkerIterator.Create("DoomerfallGizmoKit");
		Inventory k;
		while (k = Inventory(it.Next()))
			if (!k.Owner && (k.pos.xy - (x, y)).Length() < 6) return k;
		return null;
	}

	void PressUse(PlayerPawn p)
	{
		uint saved = players[0].cmd.buttons;
		players[0].cmd.buttons |= BT_USE;
		players[0].usedown = false;
		p.CheckUse();
		players[0].cmd.buttons = saved;
	}

	// Kit spots are empty; each set-down machine stands at its spot once, with a live machine (or a husk) beside it.
	void Check(String when)
	{
		int back = 0;
		for (int i = 0; i < kitX.Size(); i++)
		{
			let k = KitAt(kitX[i], kitY[i]);
			if (k) { back++; Console.Printf("PGSEEN %s: kit spot %.0f %.0f has %s", when, kitX[i], kitY[i], k.GetClassName()); }
		}
		Report(kitX.Size() > 0 && back == 0, String.Format("%s: the %d taken kits are gone (%d back)", when, kitX.Size(), back));
		int wrong = 0;
		for (int i = 0; i < anchorX.Size(); i++)
		{
			int anchors = CountClass("DoomerfallGizmoAnchor", anchorX[i], anchorY[i], 4);
			int machines = 0;
			let it = ThinkerIterator.Create("DoomerfallGizmoAnchor");
			DoomerfallGizmoAnchor a;
			while (a = DoomerfallGizmoAnchor(it.Next()))
				if (!a.Owner && (a.pos.xy - (anchorX[i], anchorY[i])).Length() < 4 && a.device && (a.device.pos.xy - a.pos.xy).Length() < 4) machines++;
			if (anchors != 1 || machines != 1) wrong++;
			Console.Printf("PGSEEN %s: set-down spot %.0f %.0f has %d anchors, %d with their machine", when, anchorX[i], anchorY[i], anchors, machines);
		}
		Report(anchorX.Size() > 0 && wrong == 0, String.Format("%s: the %d set-down machines stand where they were put, once each (%d wrong)", when, anchorX.Size(), wrong));
		Console.Printf("PGCOUNT %s: anchors %d, Tome machines %d, kits on the floor %d", when, CountClass("DoomerfallGizmoAnchor", 0, 0, 0),
			CountClass("DRLAX_TomeOfSinsObject", 0, 0, 0), CountClass("DoomerfallGizmoKit", 0, 0, 0));
		Report(CountClass("DoomerfallGizmoAnchor", 0, 0, 0) == anchorX.Size(), String.Format("%s: no extra anchors (%d, expected %d)", when,
			CountClass("DoomerfallGizmoAnchor", 0, 0, 0), anchorX.Size()));
	}

	void UseWayOut(PlayerPawn p)
	{
		if (timer == 10) { p.SetOrigin(arrival, false); p.vel = (0, 0, 0); p.angle = arrivalAngle + 180; p.pitch = 0; }
		if (timer == 14) CVar.FindCVar("dd_tm_use").SetInt(1);
	}

	bool UseTownDoor(PlayerPawn p)
	{
		if (level.maptime < 8 || CVar.FindCVar("dd_sync_df_phase").GetInt() != 3) return false;
		vector3 tdoor = (DOORDATA[0], DOORDATA[1], DOORDATA[2]);
		vector2 normal = (DOORDATA[3], DOORDATA[4]);
		p.SetOrigin((tdoor.xy + normal * 48, tdoor.z), false);
		p.vel = (0, 0, 0);
		p.angle = atan2(-normal.y, -normal.x);
		p.pitch = 0;
		return true;
	}

	override void WorldTick()
	{
		if (phase == 99 || !playeringame[0] || !players[0].mo) return;
		let p = players[0].mo;
		p.bNOTARGET = true;
		bool inside = Inside();
		if (inside) RemoveMonsters();
		timer++;
		if (timer > 35 * 45) { Report(false, String.Format("stuck in step %d (mode %d)", phase, MODE)); Finish(); return; }
		if (MODE == 0) TakeRun(p, inside);
		else if (MODE == 1) LoadInRun(p, inside);
		else LoadOutRun(p, inside);
	}

	void TakeRun(PlayerPawn p, bool inside)
	{
		switch (phase)
		{
		case 0: // Town: enter by the town door.
			if (inside) { phase = 1; timer = 0; break; }
			if (!UseTownDoor(p)) { timer = min(timer, 1); break; }
			if (timer >= 12) { CVar.FindCVar("dd_tm_use").SetInt(1); phase = 1; timer = 0; }
			break;
		case 1: // Inside: settle, find the map kits.
			if (!inside) break;
			if (arrival == (0, 0, 0)) { arrival = p.pos; arrivalAngle = p.angle; Console.Printf("PGARRIVAL %.3f %.3f %.3f %.3f", arrival.x, arrival.y, arrival.z, arrivalAngle); }
			if (++insideFor < 35 * 3) break;
			{
				let it = ThinkerIterator.Create("DoomerfallGizmoKit");
				Inventory k;
				while (k = Inventory(it.Next()))
					if (!k.Owner) { kitX.Push(k.pos.x); kitY.Push(k.pos.y); kitClass.Push(k.GetClassName()); }
			}
			Console.Printf("PGCOUNT before: %d map kits", kitX.Size());
			Report(kitX.Size() > 0, String.Format("the dungeon has %d seeded map kits", kitX.Size()));
			if (kitX.Size() == 0) { Finish(); break; }
			phase = 10; timer = 0; kitIndex = 0;
			break;
		case 10: // One kit every 3 seconds: stand on it, look down, press Use.
			if (kitIndex >= kitX.Size()) { phase = 2; timer = 0; break; }
			if (timer == 1)
			{
				let k = KitAt(kitX[kitIndex], kitY[kitIndex]);
				if (k) { p.SetOrigin(k.pos, false); p.vel = (0, 0, 0); p.pitch = 80; }
			}
			if (timer == 5)
			{
				let k = KitAt(kitX[kitIndex], kitY[kitIndex]);
				Console.Printf("PGUSE %s at %.0f %.0f", k ? k.GetClassName() : 'nothing', kitX[kitIndex], kitY[kitIndex]);
				PressUse(p);
			}
			if (timer == 35 * 3) { kitIndex++; timer = 0; }
			break;
		case 2: // Kits gone; each became an anchor with its machine.
			if (timer < 35) break;
			for (int i = 0; i < kitX.Size(); i++)
			{
				Report(KitAt(kitX[i], kitY[i]) == null, String.Format("took %s at %.0f %.0f with Use", kitClass[i], kitX[i], kitY[i]));
				Console.Printf("PGKIT %.3f %.3f %s", kitX[i], kitY[i], kitClass[i]);
			}
			{
				let it = ThinkerIterator.Create("DoomerfallGizmoAnchor");
				DoomerfallGizmoAnchor a;
				while (a = DoomerfallGizmoAnchor(it.Next()))
					if (!a.Owner)
					{
						anchorX.Push(a.pos.x); anchorY.Push(a.pos.y);
						Console.Printf("PGANCHOR %.3f %.3f %s machine %s amount %d", a.pos.x, a.pos.y, a.GetClassName(), a.device ? a.device.GetClassName() : 'none', a.Amount);
					}
			}
			Report(anchorX.Size() == kitX.Size(), String.Format("Daggerfall used each taken kit and Doom set down %d machines for %d kits", anchorX.Size(), kitX.Size()));
			p.pitch = 0;
			phase = 3; timer = 0; insideFor = 0;
			break;
		case 3: // Leave by the way in.
			if (!inside) { phase = 4; timer = 0; break; }
			UseWayOut(p);
			if (timer > 70) timer = 0;
			break;
		case 4: // Town: back in.
			if (inside) { phase = 5; timer = 0; insideFor = 0; break; }
			if (timer < 70) break;
			UseTownDoor(p);
			if (timer == 82) CVar.FindCVar("dd_tm_use").SetInt(1);
			if (timer > 35 * 8) timer = 60;
			break;
		case 5: // Inside again: check, then the inside autosave.
			if (++insideFor < 35 * 3) break;
			Check("after leaving and coming back");
			Console.Printf("PGSAVE inside");
			LevelLocals.MakeAutoSave();
			phase = 6; timer = 0;
			break;
		case 6:
			if (timer >= 35 * 4) { phase = 11; timer = 0; }
			break;
		case 11: // Leave again, then the town autosave.
			if (!inside) { phase = 7; timer = 0; break; }
			UseWayOut(p);
			if (timer > 70) timer = 0;
			break;
		case 7:
			if (timer == 35 * 4) { Console.Printf("PGSAVE town"); LevelLocals.MakeAutoSave(); }
			if (timer == 35 * 10) Finish();
			break;
		}
	}

	void LoadInRun(PlayerPawn p, bool inside)
	{
		switch (phase)
		{
		case 0: break;
		case 1:
			if (!inside || ++insideFor < 35 * 3) break;
			Check("after loading the save made inside");
			phase = 2; timer = 0;
			break;
		case 2:
			if (!inside) { phase = 3; timer = 0; break; }
			UseWayOut(p);
			if (timer > 70) timer = 0;
			break;
		case 3:
			if (inside) { phase = 4; timer = 0; insideFor = 0; break; }
			if (timer < 70) break;
			UseTownDoor(p);
			if (timer == 82) CVar.FindCVar("dd_tm_use").SetInt(1);
			if (timer > 35 * 8) timer = 60;
			break;
		case 4:
			if (++insideFor < 35 * 3) break;
			Check("after the load, leaving and coming back");
			Finish();
			break;
		}
	}

	void LoadOutRun(PlayerPawn p, bool inside)
	{
		switch (phase)
		{
		case 0: break;
		case 1:
			if (inside) { phase = 2; timer = 0; insideFor = 0; break; }
			if (timer < 70) break;
			UseTownDoor(p);
			if (timer == 82) CVar.FindCVar("dd_tm_use").SetInt(1);
			if (timer > 35 * 8) timer = 60;
			break;
		case 2:
			if (++insideFor < 35 * 3) break;
			Check("after loading the town save in a new launch (rebuilt from Daggerfall's record)");
			Finish();
			break;
		}
	}
}
