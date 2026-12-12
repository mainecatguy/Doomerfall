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
		// DRLA's own classes first, so the set is the same every time (its replacement of a stock monster is a random
		// pick, and the Cyberdemon's can be two Bruiser Brothers); stock names for a set without DRLA.
		n += Put(p, "RLFormerHumanPistol,ZombieMan,DoomImp", "pack");
		n += Put(p, "RLFormerSergeantShotgun,ShotgunGuy,DoomImp", "pack");
		n += Put(p, "RLImp,DoomImp", "pack");
		n += Put(p, "RLDemon,Demon,DoomImp", "pack");
		n += Put(p, "RLHellKnight,HellKnight,ShotgunGuy", "leader");
		n += Put(p, "RLCyberdemon,Cyberdemon,RLBaronOfHell,BaronOfHell,HellKnight", "boss");
		// A titan is a Black and White monster (doomerfall_encounters.txt). Those classes come from a monster mod the play
		// set does not load today, so the first listed class that exists and fits is used.
		n += Put(p, "BlackImp1,WhiteImp2,RLBaronOfHell,BaronOfHell,HellKnight", "titan");
		n += Put(p, "RLFormerCommandoBattleRifle,ChaingunGuy,DoomImp", "quest");
		DDLog.Debug(String.Format("MTBAKE spawned %d", n));
	}

	// Places one monster of the first listed class that fits: a spot in sight of the player if there is one, else any
	// spot that fits, from near to far. DRLA's replacements spawn through a spawner, so the role is given to the
	// monster that stands on the spot a moment later (MTBakeRole).
	int Put(PlayerPawn p, String classes, String role)
	{
		Array<String> names;
		classes.Split(names, ",");
		for (int k = 0; k < names.Size(); k++)
		{
			class<Actor> type = names[k];
			if (!type) { DDLog.Debug(String.Format("MTBAKE no class %s", names[k])); continue; }
			let def = GetDefaultByType(type);
			for (int pass = 0; pass < 2; pass++)
				for (int dist = 96; dist <= 1280; dist += 64)
					for (int i = 0; i < 24; i++)
					{
						double ang = p.angle + (i % 2 ? 1 : -1) * (i / 2) * 15;
						Vector3 at = (p.pos.xy + Actor.AngleToVector(ang, dist), p.pos.z);
						let a = Actor.Spawn(type, at, ALLOW_REPLACE);
						if (!a) continue;
						a.SetZ(a.floorz);
						bool fits = a.TestMobjLocation() && a.ceilingz - a.floorz >= max(def.height, a.height) && abs(a.pos.z - p.pos.z) <= 64
							&& !Crowded(a) && (pass == 1 || p.CheckSight(a, SF_IGNOREVISIBILITY));
						if (!fits)
						{
							a.Destroy();
							continue;
						}
						let mark = MTBakeRole(Actor.Spawn("MTBakeRole", a.pos));
						mark.role = role;
						mark.player = p;
						DDLog.Debug(String.Format("MTBAKE put %s for %s at %d units%s", names[k], role, dist, pass ? " (out of sight)" : ""));
						return 1;
					}
			DDLog.Debug(String.Format("MTBAKE no room for %s", names[k]));
		}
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
			if (role == "leader" || role == "boss") best.bBoss = true;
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
