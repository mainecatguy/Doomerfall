version "4.14"

// Outdoor quest ambush (quest_foes.py run NAME --quest QUEST --town --outdoor). Outdoor quest ambushes are mook packs
// (outdoorpacks 01); the only monsters near the player in this test are theirs. Every few seconds: hurt one (the quest's
// 'injured'), then kill the whole pack, so its leader dies. After two waves, walks to each Daggerfall pile in view
// (DoomerfallWorldItem, an outdoor drop) and presses Use on it, so Daggerfall's loot window opens (the Daggerfall test
// takes everything and closes it). --away: before that, steps out of the town and back, so the pile leaves
// Daggerfall's scene and must be put back from the location record. Static, so the state survives Doom's map changes.
class QFOutdoor : StaticEventHandler
{
	const WAVECOUNT = 1;   // R0C11Y19 sends all its waves within a minute; one sweep kills them all
	const AWAYSTEPS = 1;   // one 6000-unit step leaves the town map, and Daggerfall drops the pile from its scene (run a0)
	int timer, step, waves, useTimer, uses, awayStep, awayTimer;
	bool done;

	// --away: one 6000-unit step every 5 s once Daggerfall has settled; south first, then back north, then 10 s to settle.
	bool Away(PlayerPawn p)
	{
		if (!@AWAY@ || awayStep >= AWAYSTEPS * 2 + 2) return false;
		if (awayStep == 0 && CountPiles() == 0) return false;   // wait for the leader's pile first
		if (++awayTimer < 35 * 5 || CVar.FindCVar("dd_sync_df_phase").GetInt() != 3) return true;
		awayTimer = 0;
		if (awayStep < AWAYSTEPS * 2)
		{
			double dy = awayStep < AWAYSTEPS ? -6000 : 6000;
			Console.Printf("QF away step %d on %s from %.0f %.0f %.0f, piles %d", awayStep, level.MapName, p.pos.x, p.pos.y, p.pos.z, CountPiles());
			p.SetOrigin((p.pos.x, p.pos.y + dy, p.pos.z + 64), false);
			p.vel = (0, 0, 0);
		}
		else Console.Printf("QF back on %s at %.0f %.0f %.0f, piles %d", level.MapName, p.pos.x, p.pos.y, p.pos.z, CountPiles());
		awayStep++;
		return true;
	}

	static void Note(Actor mo, String what)
	{
		String n = String.Format("%s", mo.GetClassName());
		if (mo.bISMONSTER || mo is "DoomerfallWorldItem") Console.Printf("QF %s %s at %.0f %.0f %.0f health %d tic %d", what, n, mo.pos.x, mo.pos.y, mo.pos.z, mo.health, level.maptime);
	}
	override void WorldThingSpawned(WorldEvent e) { if (e.thing && level.maptime > 2) Note(e.thing, "spawned"); }
	override void WorldThingDestroyed(WorldEvent e) { if (e.thing && level.maptime > 2) Note(e.thing, "destroyed"); }

	void PressUse(PlayerPawn p)
	{
		uint saved = players[0].cmd.buttons;
		players[0].cmd.buttons |= BT_USE;
		players[0].usedown = false;
		p.CheckUse();
		players[0].cmd.buttons = saved;
	}

	int CountPiles()
	{
		int n = 0;
		let it = ThinkerIterator.Create("DoomerfallWorldItem");
		while (it.Next()) n++;
		return n;
	}

	override void WorldTick()
	{
		if (!playeringame[0] || !players[0].mo || done) return;
		let p = players[0].mo;
		p.bNOTARGET = true;
		players[0].cheats |= CF_GODMODE;
		Actor any, mo;
		int living = 0;
		let it = ThinkerIterator.Create("Actor");
		while (mo = Actor(it.Next()))
			if (mo.bISMONSTER && mo.health > 0 && p.Distance2D(mo) < 6000)
			{
				living++;
				any = mo;
			}
		// --wild: step well out of the town, so the area becomes the open wilderness.
		if (@WILD@ && level.MapName.Left(3) ~== "DDT")
		{
			if (level.maptime % (35 * 5) == 0 && CVar.FindCVar("dd_sync_df_phase").GetInt() == 3)
			{
				Console.Printf("QF leaving town from %.0f %.0f %.0f", p.pos.x, p.pos.y, p.pos.z);
				p.SetOrigin((p.pos.x, p.pos.y - 6000, p.pos.z + 64), false);
				p.vel = (0, 0, 0);
			}
			return;
		}
		if (level.maptime % 350 == 1) Console.Printf("QF outdoor map %s monsters %d waves %d piles %d", level.MapName, living, waves, CountPiles());
		if (waves >= WAVECOUNT)
		{
			if (Away(p)) return;
			Pickup(p);
			return;
		}
		if (!any) { timer = 0; return; }
		if (++timer < 35 * 6) return;
		timer = 0;
		if (step++ % 2 == 0) { Console.Printf("QF hurt a monster, %d living", living); any.DamageMobj(p, p, 3, 'None', DMG_FORCED); return; }
		Console.Printf("QF kill the pack, %d living", living);
		it = ThinkerIterator.Create("Actor");
		while (mo = Actor(it.Next()))
			if (mo.bISMONSTER && mo.health > 0 && p.Distance2D(mo) < 6000)
				mo.DamageMobj(p, p, mo.health + 1000, 'None', DMG_FORCED);
		waves++;
		Console.Printf("QF wave %d killed", waves);
	}

	// Each pile in turn: stand 40 units from it, look at it, press Use. Stops 15 s after no pile is left, so the turn-in can run.
	void Pickup(PlayerPawn p)
	{
		if (++useTimer < 35 * 5) return;
		useTimer = 0;
		DoomerfallWorldItem pile = null;
		let it = ThinkerIterator.Create("DoomerfallWorldItem");
		pile = DoomerfallWorldItem(it.Next());
		if (!pile || uses >= 4)
		{
			Console.Printf("QF piles left %d after %d presses", CountPiles(), uses);
			if (waves >= WAVECOUNT + 3) { done = true; Console.Printf("QFDONE outdoor"); }
			waves++;
			return;
		}
		vector2 dir = (1, 0);
		p.SetOrigin((pile.pos.x - dir.x * 40, pile.pos.y - dir.y * 40, pile.floorz), false);
		p.vel = (0, 0, 0);
		p.angle = 0;
		double eye = p.pos.z + p.player.viewheight;
		p.pitch = atan2(eye - pile.pos.z, 40);
		Console.Printf("QF use on pile %s at %.0f %.0f %.0f", pile.dfId, pile.pos.x, pile.pos.y, pile.pos.z);
		PressUse(p);
		uses++;
	}
}
