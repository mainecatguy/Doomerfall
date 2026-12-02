version "4.14"

// Outdoor guards test (tools/outdoor_guards/outdoor_guards.py). Modes in @MODE@: pickpocket, spawner, hours (Daggerfall
// commits the crime) and watchman (this shoots a town watchman). Test only; the player is in god mode.
class OGHarness : StaticEventHandler
{
	static const double DOORDATA[] = { @DOOR@ };
	const LIMIT = 35 * 150;
	int phase, timer, guardsSeen, startDist, closest, hurt, before;
	bool next;
	vector3 land;
	double landAngle;

	static bool Inside() { return level.MapName.Left(3) ~== "DDS"; }

	static int Guards()
	{
		int n = 0;
		for (int i = 1; i < MAXPLAYERS; i++)
			if (playeringame[i] && players[i].mo && players[i].mo.health > 0) n++;
		return n;
	}

	static Actor Guard()
	{
		for (int i = 1; i < MAXPLAYERS; i++)
			if (playeringame[i] && players[i].mo && players[i].mo.health > 0) return players[i].mo;
		return null;
	}

	int Nearest(Actor p)
	{
		double best = 100000;
		for (int i = 1; i < MAXPLAYERS; i++)
			if (playeringame[i] && players[i].mo && players[i].mo.health > 0) best = min(best, p.Distance2D(players[i].mo));
		return int(best);
	}

	void AtDoor(PlayerPawn p, double away)
	{
		p.SetOrigin((DOORDATA[0] + DOORDATA[3] * away, DOORDATA[1] + DOORDATA[4] * away, DOORDATA[2]), false);
		p.vel = (0, 0, 0);
		p.angle = atan2(-DOORDATA[4], -DOORDATA[3]);
		p.pitch = 0;
	}

	static void Corpses(String tag)
	{
		let it = ThinkerIterator.Create((class<Actor>)("DFCorpse"));
		Actor mo;
		int count = 0, shown = 0;
		while (mo = Actor(it.Next()))
		{
			Console.Printf("OGCORPSE %s %08x%08x %.0f %.0f %s %s", tag, mo.args[1], mo.args[0], mo.pos.x, mo.pos.y, TexMan.GetName(mo.picnum), mo.bINVISIBLE ? "hidden" : "shown");
			count++;
			if (!mo.bINVISIBLE) shown++;
		}
		Console.Printf("OGCOUNT %s corpses %d shown %d", tag, count, shown);
	}

	void ListGuards(String tag, Actor p)
	{
		for (int i = 1; i < MAXPLAYERS; i++)
			if (playeringame[i] && players[i].mo && players[i].mo.health > 0)
			{
				let g = players[i].mo;
				Console.Printf("OGGUARD %s slot %d at %.0f %.0f dist %.0f sprite %s weapon %s", tag, i, g.pos.x, g.pos.y, p.Distance2D(g), TexMan.GetName(g.picnum),
					players[i].ReadyWeapon ? players[i].ReadyWeapon.GetClassName() : 'none');
			}
	}

	// Civilians are not harmed by guard bots (owner, 2026-12-01): a guard bot's hit on the nearest townsperson must do nothing.
	void Civilian(Actor p)
	{
		Actor g;
		for (int i = 1; i < MAXPLAYERS && !g; i++)
			if (playeringame[i] && players[i].mo && players[i].mo.health > 0) g = players[i].mo;
		Actor t;
		double range = 1e9;
		let it = ThinkerIterator.Create((class<Actor>)("DFTownsperson"));
		Actor mo;
		while (mo = Actor(it.Next()))
			if (mo.health > 0 && mo.bSHOOTABLE && p.Distance2D(mo) < range) { range = p.Distance2D(mo); t = mo; }
		if (!g || !t) { Console.Printf("OGCIVILIAN skipped (guard %d townsperson %d)", g != null, t != null); return; }
		int h = t.health;
		t.DamageMobj(g, g, 1000, 'None');
		Console.Printf("OGCIVILIAN guard bot hit a townsperson: health %d -> %d %s", h, t.health, t.health == h ? "pass" : "FAIL");
	}

	override void NetworkProcess(ConsoleEvent e)
	{
		if (e.Name == "og_next") next = true;
	}

	void Rest(String want, int to)
	{
		Console.Printf("OGREST %s", want);
		next = false;
		phase = to;
		timer = 0;
	}

	override void WorldTick()
	{
		if (phase == 99 || !playeringame[0] || !players[0].mo) return;
		let p = players[0].mo;
		String mode = "@MODE@";
		players[0].cheats |= CF_GODMODE;
		timer++;
		if (timer > LIMIT) { Console.Printf("OGDONE timeout phase %d", phase); phase = 99; return; }
		switch (phase)
		{
		case 0:	// Stand outside the Gothway tavern, where townspeople walk at noon; untargetable until the guards come.
			p.bNOTARGET = true;
			if (level.maptime < 8 || CVar.FindCVar("dd_sync_df_phase").GetInt() != 3) break;
			if (timer < 300) { AtDoor(p, 64); p.angle += 180; break; }
			if (mode == "watchman")
			{
				Actor best;
				double range = 1e9;
				let it = ThinkerIterator.Create((class<Actor>)("DFTownsperson"));
				Actor mo;
				while (mo = Actor(it.Next()))
					if (TexMan.GetName(mo.picnum).IndexOf("399") >= 0 && p.Distance2D(mo) < range) { range = p.Distance2D(mo); best = mo; }
				if (!best && timer % (35 * 5) == 0)
				{
					// About one townsperson in 32 is a watchman. None near: jump to the townsperson farthest away, which
					// sweeps the town as the treadmill brings in the people around each spot.
					it = ThinkerIterator.Create((class<Actor>)("DFTownsperson"));
					Actor pick = null;
					double far = -1;
					int seen = 0;
					while (mo = Actor(it.Next())) { seen++; if (p.Distance2D(mo) > far) { far = p.Distance2D(mo); pick = mo; } }
					Console.Printf("OGPEOPLE %d near, none a watchman; jumping %.0f", seen, far);
					if (pick) p.SetOrigin((pick.pos.x, pick.pos.y, pick.floorz), false);
				}
				if (!best) { if (timer > 35 * 140) { Console.Printf("OGDONE no watchman"); phase = 99; } break; }
				Console.Printf("OGWATCHMAN %08x%08x at %.0f %.0f dist %.0f %s", best.args[1], best.args[0], best.pos.x, best.pos.y, range, TexMan.GetName(best.picnum));
				// Shoot him from 256 units, so the guard that takes his place is near enough to block rest.
				p.SetOrigin((best.pos.x - 256 * cos(best.angle), best.pos.y - 256 * sin(best.angle), best.floorz), false);
				p.angle = p.AngleTo(best);
				best.Die(p, p);
			}
			phase = 1;
			timer = 0;
			break;
		case 1:	// Wait for Daggerfall's guards to arrive as bots.
			if (Guards() == 0) { if (timer > 35 * 40) { Console.Printf("OGDONE no guard came"); phase = 99; } break; }
			if (timer < 35) break;
			guardsSeen = Guards();
			ListGuards("arrived", p);
			Console.Printf("OGSHOT arrived");
			p.bNOTARGET = false;
			startDist = Nearest(p);
			closest = startDist;
			before = p.player.damagecount;
			hurt = 0;
			phase = 2;
			timer = 0;
			break;
		case 2:	// Let them hunt for ten seconds.
			closest = min(closest, Nearest(p));
			for (int i = 1; i < MAXPLAYERS; i++)
				if (playeringame[i] && players[i].mo && players[i].mo.health > 0 && (players[i].cmd.buttons & BT_ATTACK)) { hurt++; break; }
			if (timer < 35 * 10) break;
			Console.Printf("OGHUNT guards %d nearest at start %d, closest %d, tics a guard fired %d", Guards(), startDist, closest, hurt);
			ListGuards("hunting", p);
			Civilian(p);
			Rest("near", 3);
			break;
		case 3:
			if (!next) break;
			if (mode == "pickpocket") { phase = 10; timer = 0; break; }
			phase = 20;
			timer = 0;
			break;
		case 10:	// Into the tavern and out again: Daggerfall keeps its guards, so they must come back.
			p.bNOTARGET = true;
			if (Inside()) { land = p.pos; landAngle = p.angle; Console.Printf("OGINSIDE %s with %d guards outside", level.MapName, guardsSeen); phase = 11; timer = 0; break; }
			AtDoor(p, 48);
			if (timer == 10) CVar.FindCVar("dd_tm_use").SetInt(1);
			if (timer > 35 * 20) { Console.Printf("OGDONE door did not open"); phase = 99; }
			break;
		case 11:
			if (timer == 35 * 3) { p.SetOrigin(land, false); p.angle = landAngle + 180; p.vel = (0, 0, 0); }
			if (timer == 35 * 3 + 6) CVar.FindCVar("dd_tm_use").SetInt(1);
			if (!Inside() && timer > 35 * 3 + 6) { Console.Printf("OGOUTSIDE %s", level.MapName); phase = 12; timer = 0; }
			else if (timer > 35 * 25) { Console.Printf("OGDONE exit did not work"); phase = 99; }
			break;
		case 12:
			if (timer < 35 * 5) break;
			Console.Printf("OGBACK guards before the tavern %d, after %d", guardsSeen, Guards());
			ListGuards("back", p);
			Console.Printf("OGSHOT back");
			p.bNOTARGET = false;
			phase = 20;
			timer = 0;
			break;
		case 20:	// Kill every guard bot (test only) and list Daggerfall's corpses.
			for (int i = 1; i < MAXPLAYERS; i++)
				if (playeringame[i] && players[i].mo && players[i].mo.health > 0)
				{
					p.angle = p.AngleTo(players[i].mo);
					players[i].mo.DamageMobj(p, p, 1000000, 'None', DMG_FORCED);
				}
			phase = 21;
			timer = 0;
			break;
		case 21:
			if (Guards() > 0) { if (timer % 35 == 0) phase = 20; break; }
			if (timer < 35 * 4) break;
			Corpses("killed");
			Console.Printf("OGSHOT corpses");
			if (mode == "hours") { phase = 30; timer = 0; break; }
			Rest("clear", 22);
			break;
		case 22:
			if (!next) break;
			Console.Printf("OGDONE ok");
			phase = 99;
			break;
		case 30:	// hours: stay while Daggerfall's clock runs, then check rest.
			if (timer < 35 * 10) break;
			Console.Printf("OGHOURS guards now %d", Guards());
			Rest("clear", 22);
			break;
		}
	}
}
