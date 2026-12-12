version "4.14"

// Building lock test (building_locks.py). Waits outdoors until Daggerfall is in play and its test clock is set, then
// presses Use at the test door with the dd_tm_use test hook. Reports BLINSIDE when Doom enters the building, or
// BLDONE outside when the door stayed shut for 15 seconds of presses.
class BLHarness : StaticEventHandler
{
	static const double DOORDATA[] = { @DOOR@ };
	const LIMIT = 35 * 90;

	int phase, timer;
	bool done;

	override void WorldTick()
	{
		if (done || !playeringame[0] || !players[0].mo) return;
		let p = players[0].mo;
		p.bNOTARGET = true;
		players[0].cheats |= CF_GODMODE;
		bool inside = level.MapName.Left(3) ~== "DDS";
		timer++;
		if (timer > LIMIT) { Console.Printf("BLDONE timeout in phase %d", phase); done = true; return; }
		switch (phase)
		{
		case 0: // Outdoors in town, once Daggerfall is in play; a few seconds more for its test clock.
			if (inside || level.maptime < 8 || CVar.FindCVar("dd_sync_df_phase").GetInt() != 3) { timer = 0; break; }
			if (timer < 35 * 4) break;
			Console.Printf("BLNOTE outdoors (town %s)", level.MapName);
			phase = 1; timer = 0;
			break;
		case 1: // Stand at the door and press Use.
			if (inside) { Console.Printf("BLINSIDE %s", level.MapName); phase = 2; timer = 0; break; }
			if (timer > 35 * 15) { Console.Printf("BLDONE outside: the door stayed shut"); done = true; break; }
			{
				vector3 door = (DOORDATA[0], DOORDATA[1], DOORDATA[2]);
				vector2 normal = (DOORDATA[3], DOORDATA[4]);
				p.SetOrigin((door.xy + normal * 48, door.z), false);
				p.vel = (0, 0, 0);
				p.angle = atan2(-normal.y, -normal.x);
				if (timer == 12 || timer % 140 == 139) CVar.FindCVar("dd_tm_use").SetInt(1);
			}
			break;
		case 2: // Inside: a moment for the logs.
			if (timer >= 35 * 3) { Console.Printf("BLDONE inside"); done = true; }
			break;
		}
	}
}
