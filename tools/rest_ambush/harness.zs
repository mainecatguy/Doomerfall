version "4.14"

// tools/rest_ambush: a rest in Privateer's Hold interrupted by one of Daggerfall's random encounters, spawned in Doom as a
// pack. Prints RANOW <label> and waits; the driver presses Doom's rest key, reads both logs, and sends
// "netevent ra_next" through -ddqa to go on.
//   alert: the packs are alive and hunt the player (god mode), so Daggerfall's enemy alert comes up; rest is refused.
//   rest:  every monster's target cleared, then all killed (they no longer hunt, so the alert stays, as when a player
//          gets away); the driver starts Rest Until Healed and an ambush must wake the player.
//   pack:  the ambush pack in Doom, counted, then killed.

class RAHarness : StaticEventHandler
{
	static const double DDOOR[] = { @DDOOR@ };	// Privateer's Hold's door in town
	const LIMIT = 35 * 200;
	int phase, timer, waiting, before;
	bool next;

	override void NetworkProcess(ConsoleEvent e)
	{
		if (e.Name == "ra_next") next = true;
	}

	void Now(String label)
	{
		Console.Printf("RANOW %s", label);
		waiting = phase;
		next = false;
	}

	static int Living(PlayerPawn p, double range)
	{
		let it = ThinkerIterator.Create("Actor");
		Actor mo;
		int n = 0;
		while (mo = Actor(it.Next()))
			if (mo.bIsMonster && !mo.bFriendly && mo.health > 0 && mo.Distance3D(p) <= range) n++;
		return n;
	}

	static int KillAll(bool calm)
	{
		let it = ThinkerIterator.Create("Actor");
		Actor mo;
		int n = 0;
		while (mo = Actor(it.Next()))
			if (mo.bIsMonster && !mo.bFriendly && mo.health > 0)
			{
				if (calm) { mo.target = null; mo.lastheard = null; }
				mo.DamageMobj(null, null, 1000000, 'None', DMG_FORCED);
				n++;
			}
		return n;
	}

	override void WorldTick()
	{
		if (phase == 99 || !playeringame[0] || !players[0].mo) return;
		let p = players[0].mo;
		players[0].cheats |= CF_GODMODE;
		p.bNOTARGET = phase != 41;	// only the alert phase lets monsters hunt the player
		timer++;
		if (timer > LIMIT) { Console.Printf("RADONE timeout phase %d", phase); phase = 99; return; }
		if (waiting)
		{
			if (!next) return;
			waiting = 0;
			phase++;
			timer = 0;
			return;
		}
		switch (phase)
		{
		case 0:
			if (level.maptime < 8 || CVar.FindCVar("dd_sync_df_phase").GetInt() != 3 || timer < 420) break;
			phase = 40;
			timer = 0;
			break;
		case 40:	// Into Privateer's Hold (MAP01), as tools/rest_enemies does.
			if (level.MapName ~== "MAP01") { Console.Printf("RADUNGEON in"); phase = 41; timer = 0; break; }
			if (timer < 20) break;
			p.SetOrigin((DDOOR[0] + DDOOR[3] * 48, DDOOR[1] + DDOOR[4] * 48, DDOOR[2]), false);
			p.vel = (0, 0, 0);
			p.angle = atan2(-DDOOR[4], -DDOOR[3]);
			if (timer == 40) CVar.FindCVar("dd_tm_use").SetInt(1);
			if (timer > 35 * 30) { Console.Printf("RADONE dungeon door did not open"); phase = 99; }
			break;
		case 41:	// Let the packs come in and see the player.
			if (timer < 35 * 10) break;
			Console.Printf("RAMONSTERS %d living hostile, %d within 360 units", Living(p, 1e9), Living(p, 360));
			Now("alert");
			break;
		case 42:
			if (timer == 1) Console.Printf("RAKILL calm %d", KillAll(true));
			if (timer < 105) break;
			before = Living(p, 1e9);
			Console.Printf("RAMONSTERS %d living hostile before the rest", before);
			Now("rest");
			break;
		case 43:	// Doom was paused behind the rest window; the pack spawns once it runs again.
			if (timer < 35 * 3) break;
			Console.Printf("RAPACK %d living hostile, %d within 1024 units, %d before the rest", Living(p, 1e9), Living(p, 1024), before);
			Now("pack");
			break;
		case 44:
			if (timer == 1) Console.Printf("RAKILL pack %d", KillAll(false));
			if (timer < 105) break;
			Console.Printf("RADONE ok");
			phase = 99;
			break;
		}
	}
}
