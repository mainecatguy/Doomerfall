version "4.14"

// Quest people route (quest_people.py). Static, so it keeps its place in the route across map changes. OPS holds
// (op, arg) pairs: 1 door ARG (DOORS[5*ARG..]: x y z nx ny, pressed as the player's Use does from just in front of it,
// until a building map loads), 2 wait ARG seconds, 3 out of this building (from the landing the player arrived on,
// turned round, Use on the door behind it, until a town map loads), 4 travel (release -dfuitest so Doom opens
// Daggerfall's travel map and -dftraveltest picks the trip; done on another town map), 5 end.
class QPRoute : StaticEventHandler
{
	static const int OPS[] = { @OPS@ };
	static const double DOORS[] = { @DOORS@ };
	const LIMIT = 35 * 120;
	int pc, timer;
	bool done, captured;
	String stepMap, lastMap;
	Vector3 landing;
	double landAngle;

	void Next(String what)
	{
		pc++; timer = 0; stepMap = level.MapName;
		Console.Printf("QPSTEP %d %s map %s", pc, what, level.MapName);
		if (2 * pc >= OPS.Size()) { Console.Printf("QPDONE route"); done = true; }
	}

	void Use(PlayerPawn p, Vector3 at, double angle)
	{
		p.SetOrigin(at, false);
		p.vel = (0, 0, 0);
		p.angle = angle;
		p.pitch = 0;
		CVar.FindCVar("dd_tm_use").SetInt(1);
	}

	static void KillNear(PlayerPawn p)
	{
		let it = ThinkerIterator.Create("Actor");
		Actor mo;
		while (mo = Actor(it.Next()))
			if (mo.bISMONSTER && mo.health > 0 && !mo.player && !mo.bFRIENDLY && p.Distance2D(mo) < 4096) mo.DamageMobj(p, p, mo.health + 1000, 'None', DMG_FORCED);
	}

	override void WorldLoaded(WorldEvent e)
	{
		if (!done) Console.Printf("QP map %s loaded, step %d", level.MapName, pc);
	}

	override void WorldTick()
	{
		if (done || !playeringame[0] || !players[0].mo) return;
		let p = players[0].mo;
		p.bNOTARGET = true;
		players[0].cheats |= CF_GODMODE;
		if (!(level.MapName ~== lastMap)) { lastMap = level.MapName; captured = false; }
		bool building = level.MapName.Left(3) ~== "DDS";
		bool town = level.MapName.Left(3) ~== "DDT";
		bool settled = level.maptime > 8 && CVar.FindCVar("dd_sync_df_phase").GetInt() == 3;
		if (building && !captured && level.maptime >= 2) { landing = p.pos; landAngle = p.angle; captured = true; }
		if (pc == 0 && timer == 0) stepMap = level.MapName;
		timer++;
		if (level.maptime % 350 == 1) Console.Printf("QP status step %d timer %d map %s", pc, timer, level.MapName);
		int op = OPS[2 * pc], arg = OPS[2 * pc + 1];
		if (op != 2 && op != 4 && op != 5 && timer > LIMIT) { Console.Printf("QPFAIL stuck at step %d (op %d) on %s", pc, op, level.MapName); done = true; return; }
		switch (op)
		{
		case 1:
			if (building && !(level.MapName ~== stepMap)) { Next("in a building"); break; }
			if (town && settled && timer % (35 * 3) == 2)
				Use(p, (DOORS[5 * arg] + DOORS[5 * arg + 3] * 48, DOORS[5 * arg + 1] + DOORS[5 * arg + 4] * 48, DOORS[5 * arg + 2]), atan2(-DOORS[5 * arg + 4], -DOORS[5 * arg + 3]));
			break;
		case 2:
			if (timer > 35 * arg) Next("waited");
			break;
		case 3:
			if (town && !(level.MapName ~== stepMap)) { Next("outside"); break; }
			if (building && captured && settled && timer % (35 * 3) == 2)
			{
				double back = 24 * ((timer / (35 * 3)) % 4);	// 0, 24, 48, 72 units back toward the door
				Use(p, landing - (cos(landAngle), sin(landAngle), 0) * back, landAngle + 180);
			}
			break;
		case 4:
			if (town && !(level.MapName ~== stepMap) && level.maptime > 35 * 3) { Console.Printf("QPARRIVED map %s", level.MapName); Next("travelled"); break; }
			if (timer == 35 * 5) { CVar.FindCVar("dd_ui_test_hold").SetInt(0); Console.Printf("QP asking to travel from %s", level.MapName); }
			if (timer % (35 * 5) == 0) KillNear(p);
			if (timer > 35 * 200) { Console.Printf("QPFAIL no fast travel from %s", level.MapName); done = true; }
			break;
		case 6:	// count the quest people Doom drew here (DFNpc with args[2] 1, dd_npcs.cpp), by id
			if (timer == 1)
			{
				let it = ThinkerIterator.Create("DFNpc");
				Actor mo;
				int count;
				String ids;
				while (mo = Actor(it.Next()))
					if (mo.args[2] == 1) { count++; ids = ids .. String.Format(" %08x%08x", mo.args[1], mo.args[0]); }
				Console.Printf("QPCOUNT %d quest people on %s:%s", count, level.MapName, ids);
				Next("counted");
			}
			break;
		default:
			Console.Printf("QPDONE route"); done = true;
			break;
		}
	}
}
