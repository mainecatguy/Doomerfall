version "4.14"

// Windows Daggerfall opens by itself (own_window.py). Doom stands still in town while Daggerfall opens its test windows,
// then walks through a house door, so the last window opens while Doom is still loading the place.
class OWHarness : StaticEventHandler
{
	static const double DOORDATA[] = { @DOOR@ };
	const DOORAT = 35 * 30; // Unpaused tics in town first; each shown window pauses Doom, so this is well after them.

	int phase, timer;
	bool done;

	override void WorldTick()
	{
		if (done || !playeringame[0] || !players[0].mo) return;
		let p = players[0].mo;
		p.bNOTARGET = true;
		players[0].cheats |= CF_GODMODE;
		bool inside = level.MapName.Left(3) ~== "DDS" || level.MapName ~== "MAP01";
		timer++;
		switch (phase)
		{
		case 0:
			if (inside || CVar.FindCVar("dd_sync_df_phase").GetInt() != 3) { timer = 0; break; }
			if (timer < DOORAT) break;
			Console.Printf("OWDOOR walking to the door");
			phase = 1; timer = 0;
			break;
		case 1:
			if (inside) { Console.Printf("OWDOOR inside %s", level.MapName); phase = 2; break; }
			{
				vector3 door = (DOORDATA[0], DOORDATA[1], DOORDATA[2]);
				vector2 normal = (DOORDATA[3], DOORDATA[4]);
				p.SetOrigin((door.xy + normal * 48, door.z), false);
				p.vel = (0, 0, 0);
				p.angle = atan2(-normal.y, -normal.x);
				if (timer == 10 || timer % 140 == 139) CVar.FindCVar("dd_tm_use").SetInt(1);
			}
			break;
		}
	}
}
