version "4.10"

// Test only (tools/load_freeze/make_saves.py --exit): as saves.zs, then out of the building again through its exit door
// (turned around at the arrival point, as for the dungeon), and the town autosave after it.
// Base: makes fresh paired autosaves on the current build for the load tests.
// Town start; into Privateer's Hold (its arrival autosave is the dungeon save), out again (the town autosave is the
// outdoor save), then into a building (the building save). The building comes last because Daggerfall may open a
// message box there, which only a real key press closes. A static handler, so it is in no save.
class LFSavesExit : StaticEventHandler
{
	static const double BUILDING[] = { @BUILDING@ };
	static const double DUNGEON[] = { @DUNGEON@ };

	int phase, timer, insideFor;
	vector3 arrival;
	double arrivalAngle;

	static bool Inside() { return level.MapName.Left(3) ~== "DDS" || level.MapName ~== "MAP01"; }

	bool StandAt(PlayerPawn p, double x, double y, double z, double nx, double ny)
	{
		if (level.maptime < 8 || CVar.FindCVar("dd_sync_df_phase").GetInt() != 3) return false;
		p.SetOrigin((x + nx * 48, y + ny * 48, z), false);
		p.vel = (0, 0, 0);
		p.angle = atan2(-ny, -nx);
		p.pitch = 0;
		return true;
	}

	void Step(int next) { phase = next; timer = 0; insideFor = 0; Console.Printf("LFSTEP %d map %s", next, level.MapName); }

	void RemoveMonsters()
	{
		Actor mo;
		let it = ThinkerIterator.Create("Actor");
		while (mo = Actor(it.Next()))
			if (mo.bISMONSTER && !mo.player) mo.Destroy();
	}

	override void WorldTick()
	{
		if (phase == 99 || !playeringame[0] || !players[0].mo) return;
		let p = players[0].mo;
		p.bNOTARGET = true;
		bool inside = Inside();
		if (inside) RemoveMonsters();
		timer++;
		if (timer > 35 * 60) { Console.Printf("LFDONE stuck in step %d", phase); phase = 99; return; }
		switch (phase)
		{
		case 0: // Town: into Privateer's Hold.
			if (inside) { Step(1); break; }
			if (!StandAt(p, DUNGEON[0], DUNGEON[1], DUNGEON[2], DUNGEON[3], DUNGEON[4])) { timer = min(timer, 1); break; }
			if (timer >= 12 && timer % 35 == 12) CVar.FindCVar("dd_tm_use").SetInt(1);
			break;
		case 1: // In the dungeon: let the arrival autosave finish, then leave the way we came.
			if (!inside) { Step(2); break; }
			if (arrival == (0, 0, 0)) { arrival = p.pos; arrivalAngle = p.angle; }
			insideFor++;
			if (insideFor == 35 * 6) { p.SetOrigin(arrival, false); p.vel = (0, 0, 0); p.angle = arrivalAngle + 180; p.pitch = 0; }
			if (insideFor >= 35 * 6 + 4 && insideFor % 35 == 4) CVar.FindCVar("dd_tm_use").SetInt(1);
			break;
		case 2: // Town again: let the town autosave finish, then into the building.
			if (inside) { Step(3); break; }
			if (timer < 35 * 6) break;
			if (!StandAt(p, BUILDING[0], BUILDING[1], BUILDING[2], BUILDING[3], BUILDING[4])) break;
			if (timer % 35 == 0) CVar.FindCVar("dd_tm_use").SetInt(1);
			break;
		case 3: // In the building: let its autosave finish, then leave by the door we came in.
			if (!inside) { Step(4); break; }
			if (insideFor == 0) { arrival = p.pos; arrivalAngle = p.angle; }
			insideFor++;
			if (insideFor == 35 * 6) { p.SetOrigin(arrival, false); p.vel = (0, 0, 0); p.angle = arrivalAngle + 180; p.pitch = 0; Console.Printf("LFEXIT turned at %.1f %.1f", arrival.x, arrival.y); }
			if (insideFor >= 35 * 6 + 4 && insideFor % 35 == 4) CVar.FindCVar("dd_tm_use").SetInt(1);
			break;
		case 4: // Back in the town: let its autosave finish.
			if (inside) { Console.Printf("LFDONE back inside on %s", level.MapName); phase = 99; break; }
			if (++insideFor == 35 * 6) { Console.Printf("LFDONE ok exited to %s at %.1f %.1f", level.MapName, p.pos.x, p.pos.y); phase = 99; }
			break;
		}
	}
}
