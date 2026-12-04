version "4.14"

// Quest foe persistence route (quest_foes.py run NAME --quest QUEST [--load SAVE]). Static, so it keeps its phase across
// map changes. Fresh: once inside the building, kills one follower (dd_mon_test_kill 1) and then quest leaders
// (dd_mon_test_kill 2, -ddmontest), leaves through the building's exit door (the map change autosaves), turns round and
// goes back in through the same town door, and reports the living monsters on leaving and on coming back.
// Load: after a save loads, does the same trip without killing (from outside it only goes in).
// Dungeon: a fresh session in Privateer's Hold's town; goes in through the dungeon's door, then as Stay.
// Stay (a dungeon, whose exit this route does not know): kills as Fresh does, then only counts.
class QFRoute : StaticEventHandler
{
	static const double EXITSPOT[] = { @EXIT@ };
	static const double DOOR[] = { @DOOR@ };	// Dungeon mode: the town door into Privateer's Hold
	const KILLFROM = 35 * 25;
	const EVERY = 35 * 7;
	const KILLCOUNT = @KILLS@;
	const LIMIT = 35 * 30;
	int phase, timer, kills, atLeave;
	vector3 arrival;
	double arrivalAngle;
	bool load, stay, dungeon, entered, done;

	override void OnRegister() { load = "@MODE@" ~== "load"; dungeon = "@MODE@" ~== "dungeon"; stay = dungeon || "@MODE@" ~== "stay"; }

	static int Living()
	{
		int n = 0;
		let it = ThinkerIterator.Create("Actor");
		Actor mo;
		while (mo = Actor(it.Next()))
			if (mo.bISMONSTER && mo.health > 0 && !mo.player) n++;
		return n;
	}

	static int Corpses()
	{
		int n = 0;
		let it = ThinkerIterator.Create("Actor");
		Actor mo;
		while (mo = Actor(it.Next()))
			if (mo.bISMONSTER && mo.health <= 0 && !mo.player) n++;
		return n;
	}

	// --gone: every corpse is destroyed after the kills, so only a tombstone can keep those monsters away.
	static int DestroyCorpses()
	{
		Array<Actor> corpses;
		let it = ThinkerIterator.Create("Actor");
		Actor mo;
		while (mo = Actor(it.Next())) if (mo.bISMONSTER && mo.health <= 0 && !mo.player) corpses.Push(mo);
		for (int i = 0; i < corpses.Size(); i++) corpses[i].Destroy();
		return corpses.Size();
	}

	// One point of damage to every monster near the player, where the quest marker is, so a quest leader is 'injured'.
	static void Hurt(PlayerPawn p)
	{
		let it = ThinkerIterator.Create("Actor");
		Actor mo;
		while (mo = Actor(it.Next()))
			if (mo.bISMONSTER && mo.health > 1 && p.Distance3D(mo) < 400) mo.DamageMobj(p, p, 1, 'None', DMG_FORCED | DMG_NO_PAIN);
		Console.Printf("QF hurt the monsters nearby");
	}

	void Finish(String why) { Console.Printf("QFDONE %s", why); done = true; }

	void Press(PlayerPawn p, vector3 at, double angle)
	{
		p.SetOrigin(at, false);
		p.vel = (0, 0, 0);
		p.angle = angle;
		p.pitch = 0;
		CVar.FindCVar("dd_tm_use").SetInt(1);
	}

	override void WorldTick()
	{
		if (done || !playeringame[0] || !players[0].mo) return;
		let p = players[0].mo;
		p.bNOTARGET = true;
		players[0].cheats |= CF_GODMODE;
		bool inside = level.MapName.Left(3) ~== "DDS" || level.MapName ~== "MAP01";	// MAP01: Privateer's Hold
		bool town = level.MapName.Left(3) ~== "DDT";
		timer++;
		if (level.maptime % 350 == 1) Console.Printf("QF status phase %d timer %d map %s living %d", phase, timer, level.MapName, Living());
		switch (phase)
		{
		case 0: // Wait for the quest to start and its packs to spawn.
			if (dungeon && !inside)
			{
				if (level.maptime > 8 && CVar.FindCVar("dd_sync_df_phase").GetInt() == 3 && timer % (35 * 3) == 0)
					Press(p, (DOOR[0] + DOOR[3] * 48, DOOR[1] + DOOR[4] * 48, DOOR[2]), atan2(-DOOR[4], -DOOR[3]));
				break;
			}
			if (dungeon && !entered) { entered = true; timer = 0; Console.Printf("QFINSIDE map %s", level.MapName); }
			if (load && timer == 35 * 8)
			{
				Console.Printf("QFLOADED map %s living %d corpses %d", level.MapName, Living(), Corpses());
				phase = stay ? 1 : inside ? 2 : 3;
				timer = 0;
				break;
			}
			if (load || !inside || timer < KILLFROM) break;
			phase = 1;
			timer = 0;
			break;
		case 1: // One follower, then quest leaders.
			// Turn slowly: Daggerfall places a 'create foe' ambush 5 to 20 m away just outside its camera's view, which
			// in a small house only fits in some directions.
			p.angle += 2;
			if (timer == 35 * 3) Hurt(p);
			if (timer % EVERY != 1 || (KILLCOUNT == 0 && timer < 35 * 15)) break;	// No kills: time for the hurt and what the quest does after it.
			if (kills < KILLCOUNT)
			{
				CVar.FindCVar("dd_mon_test_kill").SetInt(kills == 0 ? 1 : 2);
				Console.Printf("QF asked for %s kill %d, living %d", kills == 0 ? "follower" : "quest leader", kills, Living());
				kills++;
				break;
			}
			if (@GONE@) Console.Printf("QFGONE destroyed %d corpses", DestroyCorpses());
			phase = stay ? 5 : 2;
			timer = 0;
			break;
		case 5:
			if (timer == 35 * @STAY@) { Console.Printf("QFSTAY living %d", Living()); Finish("route"); }
			break;
		case 2: // Leave through the exit door.
			if (town) { arrival = p.pos; arrivalAngle = p.angle; Console.Printf("QFOUTSIDE map %s", level.MapName); phase = 3; timer = 0; break; }
			if (timer == 1) { atLeave = Living(); Console.Printf("QFLEAVE living %d corpses %d", atLeave, Corpses()); }
			if (timer > LIMIT) { Console.Printf("QFFAIL could not leave"); Finish("failed"); break; }
			if (timer % (35 * 3) == 2) Press(p, (EXITSPOT[0] + EXITSPOT[3] * 40, EXITSPOT[1] + EXITSPOT[4] * 40, EXITSPOT[2]), atan2(-EXITSPOT[4], -EXITSPOT[3]));
			break;
		case 3: // Outside: turn round and go back in through the door just left.
			if (timer == 1 && load) { arrival = p.pos; arrivalAngle = p.angle; }
			if (inside) { Console.Printf("QFBACK map %s", level.MapName); phase = 4; timer = 0; break; }
			if (timer > 35 * 4 + LIMIT) { Console.Printf("QFFAIL could not go back in"); Finish("failed"); break; }
			if (timer >= 35 * 4 && timer % (35 * 3) == 0) Press(p, arrival, arrivalAngle + 180);
			break;
		case 4: // Back inside: let the list arrive, then count.
			if (timer == 35 * 8) Console.Printf("QFCOUNT living %d corpses %d", Living(), Corpses());
			if (timer < 35 * 25) break;	// Time for a turn-in after a load (-dfquestturnin).
			Console.Printf("QFREENTRY living %d, at leave %d, corpses %d", Living(), atLeave, Corpses());
			Finish("route");
			break;
		}
	}
}
