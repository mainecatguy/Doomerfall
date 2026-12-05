version "4.14"

// Quest with a far target, by real fast travel (quest_travel.py go | enter | back). Static, so it keeps its phase across
// map changes. Doors are pressed as the player's Use does (dd_tm_use) from just in front of them.
// go:    in the house, wait for Daggerfall to start the quest, out through the house's exit; in town, release -dfuitest
//        (Doom opens Daggerfall's travel map through its real command; Daggerfall's -dftraveltest presses Begin for the
//        quest's place); on the far town map, report it and wait for the autosave.
// enter: on the far town map (a load), in through the dungeon's door; wait for the dungeon's autosave.
// back:  in the dungeon (a load), hurt every monster once, kill quest leaders (dd_mon_test_kill 2, -ddmontest), out
//        through the dungeon's exit, travel home the same way, in through the house's door, wait for the turn-in.
// Hostile monsters near the player are killed outside so Daggerfall's no-travel-with-enemies-near rule cannot hold travel.
class QTRoute : StaticEventHandler
{
	static const double HOMEDOOR[] = { @HOMEDOOR@ };	// The Woodwing Residence's town door: x, y, z, nx, ny
	static const double HOMEEXIT[] = { @HOMEEXIT@ };	// its exit inside
	static const double DOOR[] = { @DOOR@ };	// the far dungeon's town door
	static const double DEXIT[] = { @DEXIT@ };	// the far dungeon's exit
	const LIMIT = 35 * 60;
	int phase, timer, kills;
	bool done;

	void Finish(String why) { Console.Printf("QTDONE %s", why); done = true; }

	void Next(String what) { phase++; timer = 0; Console.Printf("QTSTEP %d %s map %s", phase, what, level.MapName); }

	void PressDoor(PlayerPawn p, double d0, double d1, double d2, double d3, double d4, double away)
	{
		if (timer % (35 * 3) == 2)
		{
			p.SetOrigin((d0 + d3 * away, d1 + d4 * away, d2), false);
			p.vel = (0, 0, 0);
			p.angle = atan2(-d4, -d3);
			p.pitch = 0;
			CVar.FindCVar("dd_tm_use").SetInt(1);
		}
		if (timer > LIMIT) { Console.Printf("QTFAIL stuck in phase %d on %s", phase, level.MapName); Finish("failed"); }
	}

	static void KillNear(PlayerPawn p)
	{
		let it = ThinkerIterator.Create("Actor");
		Actor mo;
		while (mo = Actor(it.Next()))
			if (mo.bISMONSTER && mo.health > 0 && !mo.player && !mo.bFRIENDLY && p.Distance2D(mo) < 4096) mo.DamageMobj(p, p, mo.health + 1000, 'None', DMG_FORCED);
	}

	// Outdoors: release the travel map once, keep enemies away, report the town map travelled to.
	bool Travel(PlayerPawn p, String goal)
	{
		if (timer == 35 * 5) { CVar.FindCVar("dd_ui_test_hold").SetInt(0); Console.Printf("QT asking to travel from %s", level.MapName); }
		if (timer % (35 * 5) == 0) KillNear(p);
		if (timer > 35 * 200) { Console.Printf("QTFAIL no fast travel from %s", level.MapName); Finish("failed"); return false; }
		return true;
	}

	override void WorldLoaded(WorldEvent e)
	{
		if (!done) Console.Printf("QT map %s loaded, phase %d", level.MapName, phase);
	}

	override void WorldTick()
	{
		if (done || !playeringame[0] || !players[0].mo) return;
		let p = players[0].mo;
		p.bNOTARGET = true;
		players[0].cheats |= CF_GODMODE;
		bool dungeon = level.MapName ~== "@DMAP@" || ("@MODE@" == "enter" && level.MapName.Left(3) ~== "DDS");
		bool house = level.MapName.Left(3) ~== "DDS" && !dungeon;
		bool town = level.MapName.Left(3) ~== "DDT";
		bool settled = level.maptime > 8 && CVar.FindCVar("dd_sync_df_phase").GetInt() == 3;
		timer++;
		if (level.maptime % 350 == 1) Console.Printf("QT status phase %d timer %d map %s", phase, timer, level.MapName);
		if ("@MODE@" == "go")
		{
			switch (phase)
			{
			case 0: if (house && timer > 35 * 20) Next("leaving the house"); break;	// Daggerfall starts the quest
			case 1: if (town) { Next("in the home town"); break; } PressDoor(p, HOMEEXIT[0], HOMEEXIT[1], HOMEEXIT[2], HOMEEXIT[3], HOMEEXIT[4], 40); break;
			case 2:
				if (town && !(level.MapName ~== "DDT08733") && level.maptime > 35 * 3) { Console.Printf("QTARRIVED map %s", level.MapName); Next("at the far location"); break; }
				Travel(p, "far");
				break;
			case 3: if (timer % (35 * 5) == 0) KillNear(p); if (timer > 35 * 20) Finish("go"); break;	// the map change autosave
			}
			return;
		}
		if ("@MODE@" == "building")	// -dfbuildingmovetest: out of the house, then the test's quest move takes Doom back in
		{
			switch (phase)
			{
			case 0: if (house && timer > 35 * 12) Next("leaving the house"); break;
			case 1: if (town) { Next("outside, waiting for the quest move"); break; } PressDoor(p, HOMEEXIT[0], HOMEEXIT[1], HOMEEXIT[2], HOMEEXIT[3], HOMEEXIT[4], 40); break;
			case 2:
				if (house) { Next("back in the house"); break; }
				if (timer > 35 * 90) { Console.Printf("QTFAIL the quest move never took Doom inside"); Finish("failed"); }
				break;
			case 3:
				if (timer == 1) Console.Printf("QTPOS map %s at %.1f,%.1f,%.1f angle %.1f", level.MapName, p.pos.x, p.pos.y, p.pos.z, p.angle);
				if (timer > 35 * 15) Finish("building");
				break;
			}
			return;
		}
		if ("@MODE@" == "enter")
		{
			switch (phase)
			{
			case 0: if (dungeon) { Next("in the dungeon"); break; } if (town && settled) PressDoor(p, DOOR[0], DOOR[1], DOOR[2], DOOR[3], DOOR[4], 48); break;
			case 1: if (timer > 35 * 20) Finish("enter"); break;	// the dungeon's autosave
			}
			return;
		}
		switch (phase)	// back
		{
		case 0:
			if (!dungeon || !settled) break;
			if (timer == 35 * 10)
			{
				let it = ThinkerIterator.Create("Actor");
				Actor mo;
				while (mo = Actor(it.Next()))
					if (mo.bISMONSTER && mo.health > 1 && !mo.player) mo.DamageMobj(p, p, 1, 'None', DMG_FORCED | DMG_NO_PAIN);
				Console.Printf("QT hurt every monster");
			}
			if (timer > 35 * 14 && timer % (35 * 7) == 0 && kills < 2)
			{
				CVar.FindCVar("dd_mon_test_kill").SetInt(2);
				kills++;
				Console.Printf("QT asked for quest leader kill %d", kills);
			}
			if (kills >= 2 && timer > 35 * 32) Next("leaving the dungeon");
			break;
		case 1: if (town) { Next("outside the dungeon"); break; } PressDoor(p, DEXIT[0], DEXIT[1], DEXIT[2], DEXIT[3], DEXIT[4], 40); break;
		case 2:
			if (level.MapName ~== "DDT08733" && level.maptime > 35 * 3) { Next("home in the home town"); break; }
			Travel(p, "home");
			break;
		case 3: if (house) { Next("in the house"); break; } if (timer > 35 * 5 && settled) PressDoor(p, HOMEDOOR[0], HOMEDOOR[1], HOMEDOOR[2], HOMEDOOR[3], HOMEDOOR[4], 48); break;
		case 4: if (timer > 35 * 40) Finish("back"); break;	// -dfquestturnin uses the giver
		}
	}
}
