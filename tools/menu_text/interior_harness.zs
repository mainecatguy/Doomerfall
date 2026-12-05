version "4.14"

// Interior map backdrop (tools/menu_text/interior_run.py). Walks the player into Privateer's Hold through the town
// door, waits two seconds inside, then releases Doom's -dfuitest hold so it opens the map command (dd_ui_test_menu 3):
// inside, Daggerfall shows its interior automap.
class IBHarness : StaticEventHandler
{
	static const double DOORDATA[] = { @DOOR@ };
	int timer, insideFor;
	bool done;

	override void WorldTick()
	{
		if (done || !playeringame[0] || !players[0].mo) return;
		let p = players[0].mo;
		p.bNOTARGET = true;
		players[0].cheats |= CF_GODMODE;
		bool inside = level.MapName.Left(3) ~== "DDS" || level.MapName ~== "MAP01";
		bool ready = level.maptime >= 8 && CVar.FindCVar("dd_sync_df_phase").GetInt() == 3;
		timer++;
		if (inside)
		{
			if (ready && ++insideFor == 70)
			{
				Console.Printf("IBINSIDE %s", level.MapName);
				CVar.FindCVar("dd_ui_test_hold").SetInt(0);
				done = true;
			}
			return;
		}
		if (!ready) return;
		vector3 door = (DOORDATA[0], DOORDATA[1], DOORDATA[2]);
		vector2 normal = (DOORDATA[3], DOORDATA[4]);
		p.SetOrigin((door.xy + normal * 48, door.z), false);
		p.vel = (0, 0, 0);
		p.angle = atan2(-normal.y, -normal.x);
		if (timer == 12 || timer % 175 == 0) CVar.FindCVar("dd_tm_use").SetInt(1);
	}
}
