version "4.14"

// The whole quest on foot (quest_foes.py full NAME --guild SPACE). A fresh session outside Privateer's Hold, whose town
// map also holds the next town. Walks into the Mages Guild (Daggerfall's -dfquestfoetest QUEST:offer takes the quest from
// its real offer window), waits, walks out, into Privateer's Hold (where the test moved the quest's dungeon), has the
// quest leaders killed (dd_mon_test_kill 2, -ddmontest), walks out through the dungeon's exit and back into the guild,
// where Daggerfall's -dfquestturnin uses the quest giver as Doom's Use does.
// Scout (no --guild): only walks into the building SCOUT, so Daggerfall logs that town's Mages Guild buildings.
class QFFull : StaticEventHandler
{
	static const double GUILD[] = { @GUILD@ };	// the town door: x, y, z, nx, ny
	static const double GEXIT[] = { @GEXIT@ };	// the guild's exit inside, or all zero (then: back the way in)
	static const double DOOR[] = { @DOOR@ };	// Privateer's Hold's door
	static const double DEXIT[] = { @DEXIT@ };	// Privateer's Hold's exit
	bool scout;
	const LIMIT = 35 * 40;
	int phase, timer, kills;
	vector3 arrival;
	double arrivalAngle;
	bool done;

	static int Living()
	{
		int n = 0;
		let it = ThinkerIterator.Create("Actor");
		Actor mo;
		while (mo = Actor(it.Next()))
			if (mo.bISMONSTER && mo.health > 0 && !mo.player) n++;
		return n;
	}

	override void OnRegister() { scout = @SCOUT@ != 0; }

	void Finish(String why) { Console.Printf("QFDONE %s", why); done = true; }

	void Next(String what) { phase++; timer = 0; Console.Printf("QFSTEP %d %s map %s living %d", phase, what, level.MapName, Living()); }

	void Press(PlayerPawn p, vector3 at, double angle)
	{
		p.SetOrigin(at, false);
		p.vel = (0, 0, 0);
		p.angle = angle;
		p.pitch = 0;
		CVar.FindCVar("dd_tm_use").SetInt(1);
	}

	void PressDoor(PlayerPawn p, double d0, double d1, double d2, double d3, double d4, double away)
	{
		if (timer % (35 * 3) == 2) Press(p, (d0 + d3 * away, d1 + d4 * away, d2), atan2(-d4, -d3));
		if (timer > LIMIT) { Console.Printf("QFFAIL stuck in phase %d", phase); Finish("failed"); }
	}

	override void WorldTick()
	{
		if (done || !playeringame[0] || !players[0].mo) return;
		let p = players[0].mo;
		p.bNOTARGET = true;
		players[0].cheats |= CF_GODMODE;
		bool building = level.MapName.Left(3) ~== "DDS";
		bool dungeon = level.MapName ~== "MAP01";	// Privateer's Hold
		bool town = level.MapName.Left(3) ~== "DDT";
		timer++;
		if (level.maptime % 350 == 1) Console.Printf("QF status phase %d timer %d map %s living %d", phase, timer, level.MapName, Living());
		switch (phase)
		{
		case 0: // Town: into the guild (or the scout building).
			if (building) { arrival = p.pos; arrivalAngle = p.angle; Next("in the guild"); break; }
			if (town && level.maptime > 8 && CVar.FindCVar("dd_sync_df_phase").GetInt() == 3) PressDoor(p, GUILD[0], GUILD[1], GUILD[2], GUILD[3], GUILD[4], 48);
			break;
		case 1: // The guild: Daggerfall takes the offer. Its windows pause Doom, so this counts only unpaused time.
			if (timer < 35 * (scout ? 12 : 30)) break;
			if (scout) { Finish("scout"); break; }
			Next("leaving the guild");
			break;
		case 2: // Out of the guild.
			if (town) { Next("in town"); break; }
			if (GEXIT[3] != 0 || GEXIT[4] != 0) PressDoor(p, GEXIT[0], GEXIT[1], GEXIT[2], GEXIT[3], GEXIT[4], 40);
			else PressDoor(p, arrival.x, arrival.y, arrival.z, cos(arrivalAngle), sin(arrivalAngle), 0);	// facing back
			break;
		case 3: // Town: into Privateer's Hold.
			if (dungeon) { Next("in the dungeon"); break; }
			if (timer > 35 * 3) PressDoor(p, DOOR[0], DOOR[1], DOOR[2], DOOR[3], DOOR[4], 48);
			break;
		case 4: // The dungeon: hurt every monster once (a quest leader reports 'injured'), then kill the quest leaders.
			if (timer == 35 * 10)
			{
				let it = ThinkerIterator.Create("Actor");
				Actor mo;
				while (mo = Actor(it.Next()))
					if (mo.bISMONSTER && mo.health > 1 && !mo.player) mo.DamageMobj(p, p, 1, 'None', DMG_FORCED | DMG_NO_PAIN);
				Console.Printf("QF hurt every monster");
			}
			if (timer > 35 * 14 && timer % (35 * 7) == 0 && kills < 2)
			{
				CVar.FindCVar("dd_mon_test_kill").SetInt(2);
				kills++;
				Console.Printf("QF asked for quest leader kill %d, living %d", kills, Living());
			}
			if (kills >= 2 && timer > 35 * 32) Next("leaving the dungeon");
			break;
		case 5: // Out through the dungeon's exit.
			if (town) { Next("back in town"); break; }
			PressDoor(p, DEXIT[0], DEXIT[1], DEXIT[2], DEXIT[3], DEXIT[4], 40);
			break;
		case 6: // Town: back into the guild.
			if (building) { Next("back in the guild"); break; }
			if (timer > 35 * 10) PressDoor(p, GUILD[0], GUILD[1], GUILD[2], GUILD[3], GUILD[4], 48);
			break;
		case 7: // The guild: Daggerfall turns the quest in.
			if (timer > 35 * 30) Finish("route");
			break;
		}
	}
}
