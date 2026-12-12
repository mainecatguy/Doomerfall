version "4.14"

// Guard ids from fixed inputs (tools/guard_ids/guard_ids.py), with Daggerfall's -dfguardtest -dfguardminute. Walks into
// the Gothway tavern as tools/luck/luck_guard.zs does; kills each guard bot that comes in (test only). After the first
// call's guards are dead it autosaves (their corpses are kept under their ids) and prints GISAVED; the driver loads that
// save, Daggerfall calls guards again at the same game minute, and the harness kills those too, then prints GIDONE.
class GIHarness : StaticEventHandler
{
	static const double DOORDATA[] = { @DOOR@ };
	const LIMIT = 35 * 140;
	const MaxKills = 12;
	int phase, timer, kills, quiet, pass;

	static bool Inside() { return level.MapName.Left(3) ~== "DDS"; }

	static Actor Guard()
	{
		for (int i = 1; i < MAXPLAYERS; i++)
			if (playeringame[i] && players[i].mo && players[i].mo.health > 0) return players[i].mo;
		return null;
	}

	// The driver loaded the save: the guard test calls the guards again at the same game minute.
	override void WorldLoaded(WorldEvent e)
	{
		if (!e.IsSaveGame || phase != 5) return;
		pass = 1; kills = 0; quiet = 0; phase = 1; timer = 0;
		Console.Printf("GILOADED %s", level.MapName);
	}

	override void WorldTick()
	{
		if (phase == 9 || !playeringame[0] || !players[0].mo) return;
		let p = players[0].mo;
		p.bNOTARGET = true;
		players[0].cheats |= CF_GODMODE;
		timer++;
		if (level.maptime % (35 * 10) == 0) Console.Printf("GITICK phase %d pass %d timer %d map %s", phase, pass, timer, level.MapName);
		if (timer > LIMIT) { Console.Printf("GIDONE timeout phase %d pass %d kills %d", phase, pass, kills); phase = 9; return; }
		switch (phase)
		{
		case 0:	// Outside: walk into the tavern's door.
			if (level.maptime < 8 || CVar.FindCVar("dd_sync_df_phase").GetInt() != 3) { timer = 0; break; }
			if (Inside()) { phase = 1; timer = 0; break; }
			if (timer < 60) break;
			p.SetOrigin((DOORDATA[0] + DOORDATA[3] * 48, DOORDATA[1] + DOORDATA[4] * 48, DOORDATA[2]), false);
			p.vel = (0, 0, 0);
			p.angle = atan2(-DOORDATA[4], -DOORDATA[3]);
			if (timer == 80) CVar.FindCVar("dd_tm_use").SetInt(1);
			if (timer == 35 * 20) { Console.Printf("GIDONE door did not open"); phase = 9; }
			break;
		case 1:	// Inside: wait for the first guard.
			if (!Inside()) break;
			if (!Guard()) { if (timer > 35 * 40) { Console.Printf("GIDONE no guard came, pass %d", pass); phase = 9; } break; }
			Console.Printf("GIINSIDE %s pass %d", level.MapName, pass);
			phase = 2;
			timer = 0;
			break;
		case 2:	// Kill each guard, two seconds apart, so each corpse is kept before the next death.
		{
			if (timer % 70) break;
			let g = Guard();
			if (!g || kills >= MaxKills)
			{
				if (++quiet >= 4)
				{
					if (pass == 0) { Console.Printf("GIKILLED pass 0 kills %d", kills); phase = 5; timer = 0; }
					else { Console.Printf("GIDONE kills %d", kills); phase = 9; }
				}
				break;
			}
			quiet = 0;
			kills++;
			Console.Printf("GIKILL %d pass %d player %d at %.0f %.0f", kills, pass, g.PlayerNumber(), g.pos.x, g.pos.y);
			g.DamageMobj(p, p, 1000000, 'None', DMG_FORCED);
			break;
		}
		case 5:	// Pass 0 done: autosave with the corpses kept, then wait for the driver to load it.
			if (timer == 35 * 2) { level.MakeAutoSave(); Console.Printf("GISAVED"); }
			if (timer == 35 * 60) { Console.Printf("GIDONE the save was not loaded"); phase = 9; }
			break;
		}
	}
}
