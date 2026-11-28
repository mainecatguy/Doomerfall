version "4.14"

// Luck drops on guard kills (tools/luck/luck_guard.py), with Daggerfall's -dfguardtest and -dflucktest. Enters the
// Gothway tavern at noon as tools/town_corpses/harness.zs's guard mode does; once Daggerfall's guards come in as bots,
// kills each one in turn (test only), and logs every ammo pickup spawned. Ends 10 s after the last guard died with no
// new one, or after MaxKills.
class LGHarness : StaticEventHandler
{
	static const double DOORDATA[] = { @DOOR@ };
	const LIMIT = 35 * 140;
	const MaxKills = 12;
	int phase, timer, kills, quiet;

	static bool Inside() { return level.MapName.Left(3) ~== "DDS"; }

	static Actor Guard()
	{
		for (int i = 1; i < MAXPLAYERS; i++)
			if (playeringame[i] && players[i].mo && players[i].mo.health > 0) return players[i].mo;
		return null;
	}

	override void WorldThingSpawned(WorldEvent e)
	{
		if (e.Thing is "DoomerfallAmmoPickup" && phase == 2)
			Console.Printf("LGPICKUP %s at %.0f %.0f tic %d", e.Thing.GetClassName(), e.Thing.pos.x, e.Thing.pos.y, level.maptime);
	}

	override void WorldThingDied(WorldEvent e)
	{
		if (e.Thing && e.Thing.player && e.Thing.PlayerNumber() > 0)
			Console.Printf("LGDIED player %d at %.0f %.0f tic %d", e.Thing.PlayerNumber(), e.Thing.pos.x, e.Thing.pos.y, level.maptime);
	}

	override void WorldTick()
	{
		if (phase == 9 || !playeringame[0] || !players[0].mo) return;
		let p = players[0].mo;
		p.bNOTARGET = true;
		players[0].cheats |= CF_GODMODE;
		timer++;
		if (level.maptime % (35 * 10) == 0) Console.Printf("LGTICK phase %d timer %d sync %d map %s", phase, timer, CVar.FindCVar("dd_sync_df_phase").GetInt(), level.MapName);
		if (timer > LIMIT) { Console.Printf("LGDONE timeout phase %d kills %d", phase, kills); phase = 9; return; }
		switch (phase)
		{
		case 0:	// Outside: walk into the tavern's door.
			if (level.maptime < 8 || CVar.FindCVar("dd_sync_df_phase").GetInt() != 3) { timer = 0; break; }
			if (Inside()) { phase = 1; timer = 0; break; }
			if (timer < 60) break;			p.SetOrigin((DOORDATA[0] + DOORDATA[3] * 48, DOORDATA[1] + DOORDATA[4] * 48, DOORDATA[2]), false);
			p.vel = (0, 0, 0);
			p.angle = atan2(-DOORDATA[4], -DOORDATA[3]);
			if (timer == 80) CVar.FindCVar("dd_tm_use").SetInt(1);
			if (timer == 35 * 20) { Console.Printf("LGDONE door did not open"); phase = 9; }
			break;
		case 1:	// Inside: wait for the first guard.
			if (!Inside()) { if (timer > 35 * 20) { Console.Printf("LGDONE door did not open"); phase = 9; } break; }
			if (!Guard()) { if (timer > 35 * 40) { Console.Printf("LGDONE no guard came"); phase = 9; } break; }
			Console.Printf("LGINSIDE %s", level.MapName);
			phase = 2;
			timer = 0;
			break;
		case 2:	// Kill each guard, two seconds apart, so each Luck drop spawns and is logged before the next death.
		{
			if (timer % 70) break;
			let g = Guard();
			if (!g || kills >= MaxKills)
			{
				if (++quiet >= 5) { Console.Printf("LGDONE kills %d", kills); phase = 9; }
				break;
			}
			quiet = 0;
			kills++;
			Console.Printf("LGKILL %d player %d at %.0f %.0f seed %d", kills, g.PlayerNumber(), g.pos.x, g.pos.y, g.DD_GuardSeed());
			g.DamageMobj(p, p, 1000000, 'None', DMG_FORCED);
			break;
		}
		}
	}
}
