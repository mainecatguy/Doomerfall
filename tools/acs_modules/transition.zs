version "4.14"

// Paired map changes for the invalid-ACS-module check (tools/acs_modules/transition.py). Test only.
// Start: Daggerfall city on DDOVER01. Warp 100 tiles south of Privateer's Hold (as tools/fixed_drops/paired.zs), walk
// north into its exterior map DDT07154 (overworld -> exterior), wait, then walk south out of it until the overworld
// takes over again (exterior -> overworld, the transition in the bug report). Prints AMT lines.
class AMTHarness : StaticEventHandler
{
	int phase, timer, onExterior;

	override void WorldLoaded(WorldEvent e)
	{
		Console.Printf("AMTMAP %s", level.MapName);
	}

	override void WorldTick()
	{
		if (!playeringame[0] || !players[0].mo) return;
		let p = players[0].mo;
		timer++;
		players[0].cheats |= CF_GODMODE;
		p.bNOTARGET = true;
		bool ready = CVar.FindCVar("dd_sync_df_phase").GetInt() == 3;
		int dir = 0;
		switch (phase)
		{
		case 0:	// the start map, with Daggerfall in play
			if (!(level.MapName ~== "DDOVER01") || !ready || timer < 175) break;
			CVar.FindCVar("dd_tm_warp").SetString("14034 43610");
			Console.Printf("AMTWARP to 100 tiles south of Privateer's Hold");
			phase = 1; timer = 0;
			break;
		case 1:	// walk north into the location
			if (level.MapName ~== "DDT07154") { Console.Printf("AMTENTERED DDT07154"); phase = 2; timer = 0; break; }
			if (timer > 105) dir = 1;
			if (timer > 35 * 60) { Console.Printf("AMTDONE fail: never reached DDT07154"); phase = 9; }
			break;
		case 2:	// on the exterior map for a few seconds, then walk south out of it
			if (timer > 35 * 4) dir = -1;
			if (level.MapName ~== "DDOVER01" && ready && timer > 35 * 4) { Console.Printf("AMTLEFT to DDOVER01"); phase = 3; timer = 0; }
			if (timer > 35 * 60) { Console.Printf("AMTDONE fail: never left DDT07154"); phase = 9; }
			break;
		case 3:
			if (timer == 35 * 3) { Console.Printf("AMTDONE ok"); phase = 9; }
			break;
		}
		if (dir)
		{
			vector2 to = p.pos.xy + (0, 40 * dir);
			p.SetOrigin((to, p.CurSector.NextLowestFloorAt(to.x, to.y, p.pos.z + 64)), false);
			p.vel = (0, 0, 0);
		}
	}
}
