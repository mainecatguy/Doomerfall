version "4.14"

// Paired local war check (tools/encounter_facts/localwar_paired.py). Stands at a town's dungeon door and presses Use,
// as tools/overworld/door_harness.zs does. Inside, it waits for the planner and placer, then looks for a local war room
// (DoomerfallLocalWar). If there is none it reports the plan and stops. Otherwise it picks the closed door nearest the
// room, puts the player on the side of it that cannot see the room, waits, makes gunfire noise (A_AlertMonsters),
// waits, and presses Use on the door through the player's own use check (CheckUse with BT_USE). It then watches the room: when it wakes,
// damage between its halves, deaths, and whom the survivors target. God mode throughout; the player never fires.
// Prints LW lines; LWDONE at the end.
class LWState : Inventory
{
	Default { Inventory.MaxAmount 1; +INVENTORY.UNDROPPABLE +INVENTORY.UNTOSSABLE }
	int phase, timer;
}

class LWHarness : EventHandler
{
	static const double DOORS[] = { @DOOR@ };	// x, y, z, nx, ny of the town's dungeon door
	const LIMIT = 35 * 90;		// a runtime conversion can take most of a minute
	const SETTLE = 35 * 4;		// after the monsters appear, before looking at them
	const QUIET = 35 * 3;		// at the door before the noise, and after it
	const WATCH = 35 * 30;		// after the door opens

	bool done;
	DoomerfallLocalWar war;
	DFDoor door;
	vector3 spot, inner;
	int monstersSeen, stableTics, openTic, wakeTic;
	int crossDmg, sameDmg, toPlayer, ordinaryWoke, ordinaryAsleepAtNoise;
	int startA, startB;
	Array<Actor> ordinary;

	void Finish(String why) { Console.Printf("LWDONE %s", why); done = true; }

	static int Living(int tid)
	{
		int n = 0;
		let it = level.CreateActorIterator(tid);
		Actor m;
		while (m = it.Next()) if (m.health > 0 && m.bIsMonster) n++;
		return n;
	}

	static int AsleepCount(int tid)
	{
		int n = 0;
		let it = level.CreateActorIterator(tid);
		Actor m;
		while (m = it.Next()) if (m.health > 0 && m.bIsMonster && DoomerfallLocalWar.Asleep(m)) n++;
		return n;
	}

	static String Members(int tid)
	{
		String s = "";
		let it = level.CreateActorIterator(tid);
		Actor m;
		while (m = it.Next()) if (m.bIsMonster) s = s .. (s == "" ? "" : ",") .. m.GetClassName();
		return s;
	}

	bool InWar(Actor a) { return war && a && (a.tid == war.tidA || a.tid == war.tidB); }

	vector2 Centroid()
	{
		vector2 sum = (0, 0);
		int n = 0;
		for (int h = 0; h < 2; h++)
		{
			let it = level.CreateActorIterator(h ? war.tidB : war.tidA);
			Actor m;
			while (m = it.Next()) if (m.bIsMonster) { sum += m.pos.xy; n++; }
		}
		return n ? sum / n : sum;
	}

	// Can a player standing at `at` see any member of the room?
	bool SeesRoom(vector3 at)
	{
		let probe = Actor.Spawn("LWProbe", at);
		if (!probe) return true;
		bool seen = false;
		for (int h = 0; h < 2 && !seen; h++)
		{
			let it = level.CreateActorIterator(h ? war.tidB : war.tidA);
			Actor m;
			while (m = it.Next()) if (m.health > 0 && m.bIsMonster && probe.CheckSight(m, SF_IGNOREVISIBILITY)) { seen = true; break; }
		}
		probe.Destroy();
		return seen;
	}

	static bool StandRoom(vector3 at)
	{
		let probe = Actor.Spawn("LWBody", at);
		if (!probe) return false;
		bool ok = probe.TestMobjLocation() && probe.ceilingz - probe.floorz >= 56 && abs(probe.floorz - at.z) <= 24;
		probe.Destroy();
		return ok;
	}

	// The closed door nearest the room, with standing room on a side that cannot see the room.
	bool PickDoor()
	{
		vector2 c = Centroid();
		let it = ThinkerIterator.Create("DFDoor");
		DFDoor d, best;
		double bestDist = 1e9;
		vector3 bestSpot;
		int locked = 0, closed = 0;
		while (d = DFDoor(it.Next()))
		{
			if (!d.IsShut()) continue;
			closed++;
			vector2 mid = d.ToWorld(d.centerX, d.centerY, d.closedAngle);
			double dist = (mid - c).Length();
			if (dist > 1536 || dist >= bestDist) continue;
			vector2 n = (-sin(d.closedAngle), cos(d.closedAngle));
			for (int side = 0; side < 2; side++)
			{
				vector2 s = side ? mid - n * 44 : mid + n * 44;
				vector3 at = (s.x, s.y, d.bottom);
				if (!StandRoom(at) || SeesRoom(at)) continue;
				// The room's side of the door is the other one, nearer the room.
				vector2 o = side ? mid + n * 44 : mid - n * 44;
				if ((o - c).Length() >= (s - c).Length()) continue;
				// This room's door: with its sight blocker lifted (as when it opens), the room can be seen from here.
				d.SetSightOpen(true);
				bool through = SeesRoom(at);
				d.SetSightOpen(false);
				if (!through) continue;
				if (d.lockValue > 0) { locked++; continue; }
				best = d; bestDist = dist; bestSpot = at; inner = (o.x, o.y, d.bottom);
				break;
			}
		}
		Console.Printf("LWDOOR closed doors %d, locked candidates skipped %d, chosen %s at %.0f units from the room", closed, locked, best ? "yes" : "none", bestDist);
		if (!best) return false;
		door = best;
		spot = bestSpot;
		return true;
	}

	void Hold(PlayerPawn p)
	{
		vector2 mid = door.ToWorld(door.centerX, door.centerY, door.closedAngle);
		p.SetOrigin(spot, false);
		p.vel = (0, 0, 0);
		p.angle = atan2(mid.y - spot.y, mid.x - spot.x);
		p.pitch = 0;
	}

	override void WorldThingDamaged(WorldEvent e)
	{
		if (!war || done || !e.Thing) return;
		if (e.Thing.player && InWar(e.DamageSource)) { toPlayer += e.Damage; return; }
		if (!InWar(e.Thing) || !InWar(e.DamageSource)) return;
		if (e.Thing.tid == e.DamageSource.tid) sameDmg += e.Damage;
		else crossDmg += e.Damage;
	}

	override void WorldTick()
	{
		if (done || !playeringame[0] || !players[0].mo) return;
		let p = players[0].mo;
		let st = LWState(p.FindInventory("LWState"));
		if (!st) st = LWState(p.GiveInventoryType("LWState"));
		if (!st) return;
		players[0].cheats |= CF_GODMODE;
		bool inside = level.MapName.Left(3) ~== "DDS" || level.MapName ~== "MAP01";
		st.timer++;
		switch (st.phase)
		{
		case 0:	// Town: stand at the dungeon door and press Use once Daggerfall is in play.
			p.bNOTARGET = true;
			if (inside || level.maptime < 4 || CVar.FindCVar("dd_sync_df_phase").GetInt() != 3) break;
			p.SetOrigin((DOORS[0] + DOORS[3] * 48, DOORS[1] + DOORS[4] * 48, DOORS[2]), false);
			p.vel = (0, 0, 0);
			p.angle = atan2(-DOORS[4], -DOORS[3]);
			if (level.maptime < 8) break;
			CVar.FindCVar("dd_tm_use").SetInt(1);
			st.phase = 1;
			st.timer = 0;
			break;
		case 1:	// Wait for the dungeon, then for its monsters to be placed and settle.
			p.bNOTARGET = true;
			if (!inside)
			{
				if (st.timer > LIMIT) { Console.Printf("LWFAIL the dungeon door did not open"); Finish("failed"); }
				break;
			}
			{
				int n = 0;
				let it = ThinkerIterator.Create("Actor");
				Actor a;
				while (a = Actor(it.Next())) if (a.bIsMonster && a.health > 0) n++;
				if (n > 0 && n == monstersSeen) stableTics++; else stableTics = 0;
				monstersSeen = n;
				if (stableTics < SETTLE) { if (st.timer > LIMIT) { Console.Printf("LWFAIL no monsters placed"); Finish("failed"); } break; }
			}
			{
				let it = ThinkerIterator.Create("DoomerfallLocalWar", Thinker.STAT_USER);
				DoomerfallLocalWar w;
				int rooms = 0, both = 0;
				Array<DoomerfallLocalWar> wars;
				while (w = DoomerfallLocalWar(it.Next()))
				{
					rooms++;
					int a = Living(w.tidA), b = Living(w.tidB);
					Console.Printf("LWROOM war %d tids %d/%d half A %d asleep %d [%s], half B %d asleep %d [%s], awake %d", w.key, w.tidA, w.tidB,
						a, AsleepCount(w.tidA), Members(w.tidA), b, AsleepCount(w.tidB), Members(w.tidB), w.awake);
					if (a > 0 && b > 0) wars.Push(w);
				}
				Console.Printf("LWARRIVE map %s monsters %d local war rooms %d (both halves: %d)", level.MapName, monstersSeen, rooms, wars.Size());
				if (!wars.Size()) { Finish("nolocalwar"); break; }
				bool found = false;
				foreach (cand : wars)
				{
					war = cand;
					Console.Printf("LWTRY war %d", war.key);
					if (PickDoor()) { found = true; break; }
				}
				if (!found) { Finish("nodoor"); break; }
				Console.Printf("LWCHOSEN war %d", war.key);
				startA = Living(war.tidA);
				startB = Living(war.tidB);
				let oi = ThinkerIterator.Create("Actor");
				Actor a;
				while (a = Actor(oi.Next())) if (a.bIsMonster && a.health > 0 && !InWar(a) && !(a.tid >= DoomerfallLocalWar.FIRST_TID)) ordinary.Push(a);
				int deaf = 0;
				foreach (o : ordinary) if (o.bAmbush) deaf++;
				Console.Printf("LWORDINARY %d monsters outside local war rooms, %d of them deaf (ambush), %d asleep", ordinary.Size(), deaf, OrdinaryAsleep());
			}
			st.phase = 2;
			st.timer = 0;
			break;
		case 2:	// At the door, on the far side from the room; hearing and sight both possible now.
			p.bNOTARGET = false;
			Hold(p);
			if (st.timer == QUIET)
			{
				Console.Printf("LWBEFORE at the closed door: half A asleep %d/%d, half B asleep %d/%d, room awake %d", AsleepCount(war.tidA), Living(war.tidA),
					AsleepCount(war.tidB), Living(war.tidB), war.awake);
				ordinaryAsleepAtNoise = OrdinaryAsleep();
				p.A_AlertMonsters();	// as the player's gunfire does
				Console.Printf("LWNOISE gunfire noise at the door");
			}
			if (st.timer == 2 * QUIET)
			{
				ordinaryWoke = ordinaryAsleepAtNoise - OrdinaryAsleep();
				Console.Printf("LWAFTERNOISE half A asleep %d/%d, half B asleep %d/%d, room awake %d; ordinary monsters woken since the noise %d (of %d asleep)",
					AsleepCount(war.tidA), Living(war.tidA), AsleepCount(war.tidB), Living(war.tidB), war.awake, ordinaryWoke, ordinaryAsleepAtNoise);
				// Press Use on the door through the player's own use check, as tools/dungeon_converter/door_check does.
				p.player.usedown = false;
				p.player.cmd.buttons = BT_USE;
				p.CheckUse();
				p.player.cmd.buttons = 0;
				openTic = level.maptime;
				st.phase = 3;
				st.timer = 0;
			}
			break;
		case 3:	// Watch the room.
			if (st.timer < 35) Hold(p);
			if (st.timer == 35)
			{
				Console.Printf("LWOPEN door open %d (swung %.0f), by Use", !door.IsShut(), door.swung);
				p.vel = (0, 0, 0);
			}
			if (st.timer >= 50 && st.timer < 90)	// step into the doorway, as a player walks through
			{
				vector2 to = inner.xy - p.pos.xy;
				if (to.Length() > 8) p.vel.xy = to.Unit() * 6; else p.vel.xy = (0, 0);
			}
			if (st.timer == 90) Console.Printf("LWSTEP player %.0f units from the room side of the door", (inner.xy - p.pos.xy).Length());
			if (!wakeTic && war.awake) { wakeTic = level.maptime; Console.Printf("LWWAKE room woke %d tics after Use", wakeTic - openTic); }
			{
				int a = Living(war.tidA), b = Living(war.tidB);
				if (st.timer % 175 == 0) Console.Printf("LWWATCH t=%d half A %d/%d half B %d/%d cross-half damage %d same-half %d to player %d", st.timer, a, startA, b, startB, crossDmg, sameDmg, toPlayer);
				bool over = a == 0 || b == 0;
				if ((over && st.timer > 105 && war.ended && SurvivorsCheck()) || st.timer >= WATCH) Summary(a, b);
			}
			break;
		}
	}

	int surviveTic;
	bool SurvivorsCheck()
	{
		if (!surviveTic) surviveTic = level.maptime;
		return level.maptime - surviveTic > 35 * 3;
	}

	int OrdinaryAsleep()
	{
		int n = 0;
		foreach (o : ordinary) if (o && o.health > 0 && DoomerfallLocalWar.Asleep(o)) n++;
		return n;
	}

	void Summary(int a, int b)
	{
		int hunting = 0, left = 0;
		for (int h = 0; h < 2; h++)
		{
			let it = level.CreateActorIterator(h ? war.tidB : war.tidA);
			Actor m;
			while (m = it.Next()) if (m.health > 0 && m.bIsMonster) { left++; if (m.target && m.target.player) hunting++; }
		}
		Console.Printf("LWRESULT woke %d tics after Use; half A %d/%d half B %d/%d; cross-half damage %d, same-half %d, to player %d; war over %d; survivors %d, targeting the player %d",
			wakeTic ? wakeTic - openTic : -1, a, startA, b, startB, crossDmg, sameDmg, toPlayer, war.ended, left, hunting);
		Finish("watched");
	}
}

class LWProbe : Actor
{
	Default { Radius 8; Height 56; +NOBLOCKMAP +NOGRAVITY +NOINTERACTION }
	States { Spawn: TNT1 A -1; Stop; }
}

class LWBody : Actor
{
	Default { Radius 16; Height 56; +SOLID +NOGRAVITY +DONTSPLASH }
	States { Spawn: TNT1 A -1; Stop; }
}
