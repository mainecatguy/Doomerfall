version "4.14"

// Test only: the bake mod of tools/test_saves/magic_test.py. Loaded only while the Magic Test save is made, never by
// the game's own mods, and nothing of it is in the save (a static handler is not saved; the monsters are the mod set's
// own classes). The script fills in the @...@ values from the install's town data.
// 1. Privateer's Hold (where the base save is): walks out through the dungeon's exit.
// 2. The town: walks into the Mages Guild (Gothway Garden, Doom space @GUILD_ID@).
// 3. The guild: on "netevent mtbake_spawn" (sent by the script once the guild has loaded) places the awake test
//    monsters in sight of the player: a mixed pack of four, a pack leader, a boss, a titan and a quest monster, each
//    hunting the player. The player's god mode, used only for the walk, is turned off.
class MTBake : StaticEventHandler
{
	static const double DEXIT[] = { @DEXIT@ };	// Privateer's Hold's exit: x, y, z, nx, ny
	static const double GUILD[] = { @GUILD@ };	// the guild's town door
	int phase, timer;
	bool spawned;

	void Press(PlayerPawn p, double d0, double d1, double d2, double d3, double d4, double away)
	{
		if (timer % (35 * 3) != 2) return;
		p.SetOrigin((d0 + d3 * away, d1 + d4 * away, d2), false);
		p.vel = (0, 0, 0);
		p.angle = atan2(-d4, -d3);
		p.pitch = 0;
		CVar.FindCVar("dd_tm_use").SetInt(1);
	}

	override void WorldTick()
	{
		if (spawned || !playeringame[0] || !players[0].mo) return;
		let p = players[0].mo;
		bool building = level.MapName.Left(3) ~== "DDS";
		bool town = level.MapName.Left(3) ~== "DDT";
		bool ready = level.maptime > 8 && CVar.FindCVar("dd_sync_df_phase").GetInt() == 3;
		timer++;
		if (building) return;
		players[0].cheats |= CF_GODMODE;
		p.bNOTARGET = true;
		if (!ready) return;
		if (town) Press(p, GUILD[0], GUILD[1], GUILD[2], GUILD[3], GUILD[4], 48);
		else Press(p, DEXIT[0], DEXIT[1], DEXIT[2], DEXIT[3], DEXIT[4], 40);
	}

	override void NetworkProcess(ConsoleEvent e)
	{
		if (e.Name != "mtbake_spawn" || spawned || !playeringame[0] || !players[0].mo) return;
		let p = players[0].mo;
		spawned = true;
		players[0].cheats &= ~CF_GODMODE;
		p.bNOTARGET = false;
		int n = 0;
		n += Put(p, "ZombieMan", "pack", 0);
		n += Put(p, "ShotgunGuy", "pack", 0);
		n += Put(p, "DoomImp", "pack", 0);
		n += Put(p, "Demon", "pack", 0);
		n += Put(p, "HellKnight", "leader", 0);
		n += Put(p, "Cyberdemon", "boss", 0);
		int titan = Put(p, "BlackImp1", "titan", 0);	// a titan is one of the Black and White monsters (doomerfall_encounters.txt)
		if (!titan) titan = Put(p, "WhiteImp2", "titan", 0);
		if (!titan) titan = Put(p, "BaronOfHell", "titan", 0);
		n += titan;
		n += Put(p, "ChaingunGuy", "quest", 0);
		DDLog.Debug(String.Format("MTBAKE spawned %d", n));
	}

	// Places one monster in sight of the player, trying a ring of spots from near to far. DRLA's replacements spawn
	// through a spawner, so the role is given to the monster that stands on the spot a moment later (MTBakeRole).
	int Put(PlayerPawn p, Name cls, String role, int unused)
	{
		class<Actor> type = cls;
		if (!type) { DDLog.Debug(String.Format("MTBAKE no class %s", cls)); return 0; }
		for (int dist = 160; dist <= 640; dist += 96)
			for (int i = 0; i < 12; i++)
			{
				double ang = p.angle + (i % 2 ? 1 : -1) * (i / 2) * 30;
				Vector3 at = (p.pos.xy + AngleToVector(ang, dist), p.pos.z);
				let a = Actor.Spawn(type, at, ALLOW_REPLACE);
				if (!a) continue;
				a.SetZ(a.floorz);
				if (!a.TestMobjLocation() || !p.CheckSight(a, SF_IGNOREVISIBILITY) || abs(a.pos.z - p.pos.z) > 64 || Crowded(a))
				{
					a.Destroy();
					continue;
				}
				let mark = MTBakeRole(Actor.Spawn("MTBakeRole", a.pos));
				mark.role = role;
				mark.player = p;
				return 1;
			}
		DDLog.Debug(String.Format("MTBAKE no room for %s", cls));
		return 0;
	}

	static bool Crowded(Actor a)
	{
		let it = ThinkerIterator.Create("Actor");
		Actor o;
		while (o = Actor(it.Next()))
			if (o != a && (o.bIsMonster || o is "MTBakeRole") && a.Distance2D(o) < a.radius + max(o.radius, 24) + 16) return true;
		return false;
	}
}

// Gives its role to the monster on its spot, then removes itself (so nothing of this mod is saved).
class MTBakeRole : Actor
{
	String role;
	PlayerPawn player;
	Default { +NOINTERACTION; +NOBLOCKMAP; +INVISIBLE; }

	override void Tick()
	{
		if (GetAge() < 5) return;
		Actor best;
		double bestD = 128;
		let it = ThinkerIterator.Create("Actor");
		Actor o;
		while (o = Actor(it.Next()))
			if (o.bIsMonster && o.health > 0 && !o.player && Distance2D(o) < bestD) { best = o; bestD = Distance2D(o); }
		if (best)
		{
			// Stand-ins for the roles the encounter placer gives (DoomerfallCrowd.zs DoomerfallCrowdHold.Rank): the crowd
			// rules give a boss or a pack leader half the seconds (here the boss flag), a titan and a quest's foe none
			// (DoomerfallCrowdTestRank, the game's own test stand-in). The quest monster also carries the quest shield.
			if (role == "leader") best.bBoss = true;
			if (role == "titan" || role == "quest") best.GiveInventory("DoomerfallCrowdTestRank", 1);
			if (role == "quest") best.GiveInventory("DoomerfallQuestShield", 1);
			best.target = player;
			best.bAmbush = false;
			best.bDormant = false;
			if (best.SeeState) best.SetState(best.SeeState);
			DDLog.Debug(String.Format("MTBAKE %s %s boss %d rank %d", role, best.GetClassName(), best.bBoss, best.CountInv("DoomerfallCrowdTestRank")));
		}
		else DDLog.Debug(String.Format("MTBAKE %s: no monster on the spot", role));
		Destroy();
	}
}
