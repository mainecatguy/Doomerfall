version "4.14"

// Shop gun set, session A: walks into the building whose door is DOORDATA and stops inside. Entering autosaves (the map
// change), and that autosave is loaded by session B. No shelf is opened, so the shop is still unstocked in the save.
class SGEnter : StaticEventHandler
{
	static const double DOORDATA[] = { @DOOR@ };
	int timer;
	bool done;

	override void WorldTick()
	{
		if (done || !playeringame[0] || !players[0].mo) return;
		let p = players[0].mo;
		p.bNOTARGET = true;
		players[0].cheats |= CF_GODMODE;
		timer++;
		if (level.MapName.Left(3) ~== "DDS")
		{
			if (timer >= 35 * 8) { Console.Printf("SGDONE inside %s", level.MapName); done = true; }
			return;
		}
		if (level.maptime < 8 || CVar.FindCVar("dd_sync_df_phase").GetInt() != 3) { timer = 0; return; }
		vector2 normal = (DOORDATA[3], DOORDATA[4]);
		p.SetOrigin(((DOORDATA[0], DOORDATA[1]) + normal * 48, DOORDATA[2]), false);
		p.vel = (0, 0, 0);
		p.angle = atan2(-normal.y, -normal.x);
		p.pitch = 0;
		if (timer == 35) { CVar.FindCVar("dd_tm_use").SetInt(1); timer = 0; }
	}
}
