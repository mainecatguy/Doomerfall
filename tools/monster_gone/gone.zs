version "4.14"

// Monster gone test (monster_gone.py). Doom only, no bridge, so Daggerfall's death ledger cannot hide the result: only
// the world table's tombstone keeps a destroyed corpse's monster from coming back. Goes into Privateer's Hold, kills one
// Daggerfall monster, destroys every corpse, leaves through the exit, goes back in,
// and compares the living monsters and corpses with what was there on leaving.
class MGRoute : StaticEventHandler
{
	static const double DOOR[] = { @DOOR@ };
	static const double EXITSPOT[] = { @EXIT@ };
	const LIMIT = 35 * 20;
	int phase, timer, atLeave, destroyed;
	bool done;

	static int Count(bool dead)
	{
		int n = 0;
		let it = ThinkerIterator.Create("Actor");
		Actor mo;
		while (mo = Actor(it.Next()))
			if (mo.bISMONSTER && !mo.player && (mo.health <= 0) == dead) n++;
		return n;
	}

	void Finish(String why) { Console.Printf("MGDONE %s", why); done = true; }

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
		bool inside = level.MapName ~== "MAP01";
		timer++;
		if (level.maptime % 350 == 1) Console.Printf("MG status phase %d timer %d map %s living %d", phase, timer, level.MapName, Count(false));
		switch (phase)
		{
		case 0: // Outside: in through the dungeon door.
		case 4:
			if (inside) { Console.Printf("MGINSIDE map %s", level.MapName); phase++; timer = 0; break; }
			if (timer > LIMIT) { Console.Printf("MGFAIL no entry"); Finish("failed"); break; }
			if (level.maptime > 8 && timer % (35 * 3) == 0) Press(p, (DOOR[0] + DOOR[3] * 48, DOOR[1] + DOOR[4] * 48, DOOR[2]), atan2(-DOOR[4], -DOOR[3]));
			break;
		case 1: // Inside: kill one monster.
			if (timer == 35 * 4) // Without a bridge every monster here is a Daggerfall placement's (DDENC stock leaders).
			{
				let it = ThinkerIterator.Create("Actor");
				Actor mo;
				while (mo = Actor(it.Next())) if (mo.bISMONSTER && !mo.player && mo.health > 0) break;
				Console.Printf("MGKILL living %d, killing %s", Count(false), mo ? mo.GetClassName() : 'None');
				if (mo) mo.DamageMobj(p, p, mo.health + 1000, 'None', DMG_FORCED);
			}
			if (timer == 35 * 7)
			{
				Array<Actor> corpses;
				let it = ThinkerIterator.Create("Actor");
				Actor mo;
				while (mo = Actor(it.Next())) if (mo.bISMONSTER && !mo.player && mo.health <= 0) corpses.Push(mo);
				for (int i = 0; i < corpses.Size(); i++) corpses[i].Destroy();
				destroyed = corpses.Size();
				Console.Printf("MGDESTROYED %d corpses", destroyed);
			}
			if (timer < 35 * 9) break;
			if (!destroyed) { Console.Printf("MGFAIL no corpse to destroy"); Finish("failed"); break; }
			atLeave = Count(false);
			Console.Printf("MGLEAVE living %d corpses %d", atLeave, Count(true));
			phase = 2;
			timer = 0;
			break;
		case 2: // Leave through the exit.
			if (!inside) { Console.Printf("MGOUTSIDE map %s", level.MapName); phase = 4; timer = 0; break; }
			if (timer > LIMIT) { Console.Printf("MGFAIL could not leave"); Finish("failed"); break; }
			if (timer % (35 * 3) == 2) Press(p, (EXITSPOT[0] + EXITSPOT[3] * 40, EXITSPOT[1] + EXITSPOT[4] * 40, EXITSPOT[2]), atan2(-EXITSPOT[4], -EXITSPOT[3]));
			break;
		case 5: // Back inside: nothing may come back.
			if (timer < 35 * 5) break;
			int living = Count(false), corpses = Count(true);
			Console.Printf("MGREENTRY living %d, at leave %d, corpses %d", living, atLeave, corpses);
			Finish(living == atLeave && corpses == 0 ? "passed" : "failed");
			break;
		}
	}
}
