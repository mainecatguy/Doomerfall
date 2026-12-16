// [Doomerfall] Extraction Playtest, dungeon start (card extraction 02). With dd_extraction_playtest on, entering a
// converted dungeon through its door puts the player at a fixed spot inside it instead of the entrance, chosen from the
// spots that the dungeon's walk graph shows can walk back to the entrance.
//
// The walk graph is the converter's DFPOINTS lump (tools/dungeon_converter Program.cs BuildNodes/WritePoints):
//   S <node> <x> <y> <floor>              the map start (the entrance)
//   N <id> <x> <y> <floor> <ceiling> <block> <door>   a standing spot; door 1 when a door's space touches it
//   E <a> <b> <door>                      the player can walk from a to b (steps up only as high as a step)
// Doors are open spaces in this graph, so a path may go through any door. A door that starts locked in Daggerfall
// (DFDOORS field 12, its starting lock, above 0) closes every edge that crosses its closed leaf (the edges' own door
// flags miss most doors, so all edges are tested): the spot needs a way out through unlocked doors only. The starting
// lock is used, not the live one, so the spot stays the same.
//
// The spot is fixed per dungeon: the reachable spots in node order, picked by a seed made from the map name. A spot
// must fit the player's body on its floor, out of water and away from door leaves; the first of up to ProbeTries picks
// that fits is used. Actors are ignored by that test, so monsters do not change the spot.
//
// Only a door entry moves the player. A plain load, a New Game start or a quest move puts the player at a position of
// its own (dd_treadmill.cpp FinishHandoff, before this handler's first WorldTick); such a player is no longer where
// the map placed it at WorldLoaded, and is left there. Saves and reopened maps are left alone.
//
// No enemy at the start (card extractionstart 01, owner 2026-12-15: "Find a spot that doesn't have an enemy, if one
// doesn't exist, kill enemies in a 10ft radius of the player and then drop them"). In the paired game Daggerfall's list
// brings the dungeon's monsters a few tics after the map loads (dd_monsters.cpp, setup "monsters"), so the move waits
// for the setup gate (dd_setup.cpp) and holds it meanwhile, so the arrival autosave keeps the moved player (the arrival
// freeze, dd_bridge.cpp DD_BridgeArrivalFrozen, ends when only this hold is left; the screen still shows the old frame
// until the autosave, so the player does not see the entrance). Then the
// picks are tried in the same fixed order, and the first that fits and has no living enemy within ClearRadius is used.
// If none of the picks is clear, the first that fits is used, and the enemies within ClearRadius of it are killed
// before the player is put there; for KillWindow tics after, a monster that appears there (a spawner's monster) is too.
class DoomerfallExtractionStart : EventHandler
{
	const ProbeTries = 256;
	const DoorPad = 2;			// edges this close to a locked leaf's box are closed
	const WalkerHeight = 56;	// headroom used for the door test's height overlap
	const ClearRadius = 10 * 0.3048 * DoomerfallRules.UnitsPerMetre;	// 10 feet: 91.4 map units
	const MinWaitTics = 2;		// without a bridge: spawners placed with the map have made their monsters
	const MaxWaitTics = 210;	// never wait longer than 6 seconds (the gate's own timeout is 5)
	const KillWindow = 35;		// dd_monsters.cpp ClaimTics: how long a spawner may take

	bool pending, waiting;
	int waitFrom, killUntil, dropTic;
	Vector2 loadedAt;
	Vector3 killAt;

	static bool Enabled()
	{
		let v = CVar.FindCVar("dd_extraction_playtest");
		return v && v.GetBool();
	}

	static bool OnDungeonMap()
	{
		return Actor.DD_InRuntimeDungeon() || (level.MapName ~== "MAP01" && Wads.CheckNumForName("DFPOINTS", Wads.ns_global) >= 0);
	}

	// Same sources as door_objects.zs DFDungeonData.Read, which this mod cannot name (it is in ddruntime.pk3).
	static String ReadLump(String name)
	{
		if (Actor.DD_InRuntimeDungeon()) return Actor.DD_RuntimeDungeonLump(name);
		int lump = name == "DFPOINTS" ? Wads.CheckNumForName(name, Wads.ns_global) : Wads.CheckNumForFullName(name);
		return lump >= 0 ? Wads.ReadLump(lump) : "";
	}

	override void WorldLoaded(WorldEvent e)
	{
		pending = waiting = false;
		killUntil = 0;
		if (e.IsSaveGame || e.IsReopen || !Enabled() || !OnDungeonMap()) return;
		let mo = players[consoleplayer].mo;
		if (!mo) return;
		pending = true;
		loadedAt = mo.pos.xy;
	}

	override void WorldTick()
	{
		if (killUntil)
		{
			if (level.maptime > killUntil) killUntil = 0;
			else DoomerfallExtractionGraph.KillNear(killAt, level.maptime - dropTic);
		}
		if (pending)
		{
			pending = false;
			let mo = players[consoleplayer].mo;
			if (!mo) return;
			if ((mo.pos.xy - loadedAt).Length() > 1)
			{
				DDLog.Debug(String.Format("DDEXTRACT not a door entry: the player was placed at %.1f %.1f, the map start was %.1f %.1f; left there",
					mo.pos.x, mo.pos.y, loadedAt.x, loadedAt.y));
				return;
			}
			waiting = true;
			waitFrom = level.maptime;
			Actor.DD_ExtractionStartSetup(1);
		}
		if (!waiting) return;
		int waited = level.maptime - waitFrom;
		if (waited < MinWaitTics || (waited < MaxWaitTics && !Actor.DD_ExtractionStartSetup(0))) return;
		waiting = false;
		Place(waited);
		Actor.DD_ExtractionStartSetup(2);
	}

	void Place(int waited)
	{
		let mo = players[consoleplayer].mo;
		if (!mo) return;
		int began = MSTime();
		let graph = new("DoomerfallExtractionGraph");
		if (!graph.Load(ReadLump("DFPOINTS"), ReadLump("DFDOORS")))
		{
			DDLog.Debug("DDEXTRACT no usable walk graph (DFPOINTS); the player stays at the entrance");
			return;
		}
		int reached = graph.ReachEntrance();
		graph.CollectEnemies();
		int node = graph.Choose(mo, level.MapName, ProbeTries);
		if (node < 0)
		{
			DDLog.Debug(String.Format("DDEXTRACT no spot fits among %d that reach the entrance; the player stays at the entrance", reached));
			return;
		}
		double floor = graph.fitFloor;
		Vector3 at = (graph.nx[node], graph.ny[node], floor);
		int killed = 0;
		if (!graph.isClear)
		{
			killed = DoomerfallExtractionGraph.KillNear(at, -1);
			killAt = at;
			dropTic = level.maptime;
			killUntil = level.maptime + KillWindow;
		}
		mo.SetOrigin(at, false);
		mo.floorz = floor;
		mo.Vel = (0, 0, 0);
		mo.player.Vel = (0, 0);
		mo.ClearInterpolation();
		mo.UpdateWaterLevel(false);
		DDLog.Debug(String.Format("DDEXTRACT start node %d at %.1f %.1f floor %.1f; entrance node %d; %d of %d spots reach the entrance (%d door edges closed by %d locked doors); pick %d; %d ms",
			node, at.x, at.y, floor, graph.start, reached, graph.nx.Size(), graph.closedEdges, graph.lockedDoors, graph.pickNumber, MSTime() - began));
		if (graph.isClear)
			DDLog.Debug(String.Format("DDEXTRACT clear: no enemy within %.1f of the spot (%d living enemies in the map, %d fitting picks had one; waited %d tics)",
				ClearRadius, graph.enemies, graph.crowded, waited));
		else
			DDLog.Debug(String.Format("DDEXTRACT no clear spot among %d picks (%d fit, all with an enemy within %.1f; %d living enemies; waited %d tics): killed %d there before the drop",
				graph.pickNumber, graph.crowded, ClearRadius, graph.enemies, waited, killed));
	}
}

class DoomerfallExtractionGraph play
{
	Array<double> nx, ny;
	Array<int> nf, nDoor;
	Array<int> ea, eb, eDoor;
	Array<int> revStart, revList;	// incoming edges per node: revList[revStart[v] .. revStart[v + 1]) are the a of each a -> v
	Array<int> reach;				// 1: walks to the entrance
	Array<int> reachList;			// those nodes, in node order
	int start;
	int closedEdges, lockedDoors, pickNumber;
	double fitFloor;
	Array<double> ex, ey, ez, er, eh;	// the living enemies outside the blockmap: position, radius, height
	int enemies;						// all living enemies
	bool isClear;							// the chosen spot has no enemy within ClearRadius
	int crowded;						// fitting picks that had one

	// A living monster that is not on the player's side. A Monster-flagged spawner (DRLA's) counts: its monster appears
	// where it stands.
	static bool IsEnemy(Actor a)
	{
		return a && a.bIsMonster && !a.bFriendly && !a.player && a.health > 0;
	}

	// Within ClearRadius of a body standing at `at`: across, to the nearest side of the enemy; up and down, between the
	// two bodies.
	static bool Near(Vector3 at, double bodyHeight, double x, double y, double z, double radius, double height)
	{
		double r = DoomerfallExtractionStart.ClearRadius;
		if ((at.xy - (x, y)).Length() - radius > r) return false;
		return max(z - (at.z + bodyHeight), at.z - (z + height)) <= r;
	}

	// The living enemies are found through the blockmap around each pick; the few that are not in it are listed here.
	void CollectEnemies()
	{
		let it = ThinkerIterator.Create("Actor");
		Actor a;
		while (a = Actor(it.Next()))
		{
			if (!IsEnemy(a)) continue;
			enemies++;
			if (a.bNoBlockmap) { ex.Push(a.pos.x); ey.Push(a.pos.y); ez.Push(a.pos.z); er.Push(a.radius); eh.Push(a.height); }
		}
	}

	bool Clear(Vector3 at, double bodyHeight)
	{
		for (int i = 0; i < ex.Size(); i++) if (Near(at, bodyHeight, ex[i], ey[i], ez[i], er[i], eh[i])) return false;
		let it = BlockThingsIterator.CreateFromPos(at.x, at.y, at.z, bodyHeight, DoomerfallExtractionStart.ClearRadius, false);
		while (it.Next())
		{
			let a = it.thing;
			if (IsEnemy(a) && Near(at, bodyHeight, a.pos.x, a.pos.y, a.pos.z, a.radius, a.height)) return false;
		}
		return true;
	}

	// Kills the living enemies within ClearRadius of `at` (only those spawned at most maxAge tics ago, unless maxAge is
	// negative). Daggerfall hears of each death as of any other (the world table), and no one is credited with it.
	static int KillNear(Vector3 at, int maxAge)
	{
		let mo = players[consoleplayer].mo;
		double bodyHeight = mo ? mo.Height : 56;
		Array<Actor> doomed;
		let it = ThinkerIterator.Create("Actor");
		Actor a;
		while (a = Actor(it.Next()))
			if (IsEnemy(a) && (maxAge < 0 || a.GetAge() <= maxAge) && Near(at, bodyHeight, a.pos.x, a.pos.y, a.pos.z, a.radius, a.height)) doomed.Push(a);
		int killed = 0;
		for (int i = 0; i < doomed.Size(); i++)
		{
			a = doomed[i];
			if (!a || a.health <= 0) continue;
			a.DamageMobj(null, null, Actor.TELEFRAG_DAMAGE, 'None', DMG_FORCED | DMG_THRUSTLESS);
			if (a && a.health <= 0) killed++;
			DDLog.Debug(String.Format("DDEXTRACT kill %s at %.1f %.1f %.1f: %s", a ? a.GetClassName() : 'None', at.x, at.y, at.z, a && a.health > 0 ? "survived" : "dead"));
		}
		return killed;
	}

	bool Load(String points, String doorText)
	{
		start = -1;
		Array<String> lines, f;
		points.Split(lines, "\n", TOK_SKIPEMPTY);
		for (int i = 0; i < lines.Size(); i++)
		{
			String line = lines[i];
			if (line.ByteAt(1) != 32) continue;	// "DC " and other two-letter lines
			int kind = line.ByteAt(0);
			if (kind != 78 && kind != 69 && kind != 83) continue;	// N, E, S
			f.Clear();
			line.Split(f, " ", TOK_SKIPEMPTY);
			if (kind == 78 && f.Size() >= 8)
			{
				if (f[1].ToInt() != nx.Size()) return false;	// ids are written in order
				nx.Push(f[2].ToDouble()); ny.Push(f[3].ToDouble()); nf.Push(f[4].ToInt()); nDoor.Push(f[7].ToInt());
			}
			else if (kind == 69 && f.Size() >= 4) { ea.Push(f[1].ToInt()); eb.Push(f[2].ToInt()); eDoor.Push(f[3].ToInt()); }
			else if (kind == 83 && f.Size() >= 5) start = f[1].ToInt();
		}
		if (start < 0 || start >= nx.Size()) return false;
		CloseLockedDoors(doorText);
		return true;
	}

	// DFDOORS: slot pivotX pivotY pivotZ closedAngle x0 x1 y0 y1 z0 z1 swingDir startingLock loadId
	void CloseLockedDoors(String doorText)
	{
		Array<String> lines, f;
		doorText.Split(lines, "\n", TOK_SKIPEMPTY);
		for (int i = 0; i < lines.Size(); i++)
		{
			f.Clear();
			lines[i].Split(f, " ", TOK_SKIPEMPTY);
			if (f.Size() < 13 || f[12].ToInt() <= 0) continue;
			lockedDoors++;
			// The box is the closed leaf's, relative to the hinge (door_objects.zs DFDoor.ToWorld): turn its corners by
			// the closed angle about the pivot and take their bounds.
			double px = f[1].ToDouble(), py = f[2].ToDouble(), pz = f[3].ToDouble(), c = cos(f[4].ToDouble()), s = sin(f[4].ToDouble());
			double lx0 = f[5].ToDouble(), lx1 = f[6].ToDouble(), ly0 = f[7].ToDouble(), ly1 = f[8].ToDouble();
			double x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
			for (int k = 0; k < 4; k++)
			{
				double lx = (k & 1) ? lx1 : lx0, ly = (k & 2) ? ly1 : ly0;
				double wx = px + lx * c - ly * s, wy = py + lx * s + ly * c;
				x0 = min(x0, wx); x1 = max(x1, wx); y0 = min(y0, wy); y1 = max(y1, wy);
			}
			x0 -= DoomerfallExtractionStart.DoorPad; x1 += DoomerfallExtractionStart.DoorPad;
			y0 -= DoomerfallExtractionStart.DoorPad; y1 += DoomerfallExtractionStart.DoorPad;
			double z0 = pz + f[9].ToDouble(), z1 = pz + f[10].ToDouble();
			for (int e = 0; e < ea.Size(); e++)
			{
				int a = ea[e], b = eb[e];
				if (eDoor[e] == 2 || a < 0 || b < 0 || a >= nx.Size() || b >= nx.Size()) continue;
				if (max(nx[a], nx[b]) < x0 || min(nx[a], nx[b]) > x1 || max(ny[a], ny[b]) < y0 || min(ny[a], ny[b]) > y1) continue;
				if (max(nf[a], nf[b]) + DoomerfallExtractionStart.WalkerHeight <= z0 || min(nf[a], nf[b]) >= z1) continue;
				eDoor[e] = 2;	// closed
				closedEdges++;
			}
		}
	}

	// Marks every node with a walk to the entrance: a search from the entrance along the edges backwards.
	int ReachEntrance()
	{
		int n = nx.Size();
		revStart.Resize(n + 1);
		for (int v = 0; v <= n; v++) revStart[v] = 0;
		for (int e = 0; e < ea.Size(); e++) if (eDoor[e] != 2 && eb[e] >= 0 && eb[e] < n && ea[e] >= 0 && ea[e] < n) revStart[eb[e] + 1]++;
		for (int v = 0; v < n; v++) revStart[v + 1] += revStart[v];
		revList.Resize(revStart[n]);
		Array<int> fill;
		fill.Resize(n);
		for (int v = 0; v < n; v++) fill[v] = revStart[v];
		for (int e = 0; e < ea.Size(); e++)
		{
			if (eDoor[e] == 2 || eb[e] < 0 || eb[e] >= n || ea[e] < 0 || ea[e] >= n) continue;
			revList[fill[eb[e]]] = ea[e];
			fill[eb[e]]++;
		}
		reach.Resize(n);
		for (int v = 0; v < n; v++) reach[v] = 0;
		Array<int> queue;
		queue.Push(start);
		reach[start] = 1;
		for (int q = 0; q < queue.Size(); q++)
		{
			int v = queue[q];
			for (int k = revStart[v]; k < revStart[v + 1]; k++)
			{
				int a = revList[k];
				if (reach[a]) continue;
				reach[a] = 1;
				queue.Push(a);
			}
		}
		for (int v = 0; v < n; v++) if (reach[v] && v != start && !nDoor[v]) reachList.Push(v);
		return queue.Size();
	}

	// The fixed pick order: seeded by the map name, so the same dungeon gives the same spots in the same order on every
	// visit. The first pick that fits and is clear of enemies is used; if none of them is clear, the first that fits.
	int Choose(Actor mo, String mapName, int tries)
	{
		if (!reachList.Size()) return -1;
		int seed = -2128831035;	// FNV-1a basis 2166136261 as a signed int
		for (int i = 0; i < mapName.Length(); i++) seed = (seed ^ mapName.ByteAt(i)) * 16777619;
		seed ^= nx.Size();
		Vector3 home = mo.pos;
		bool pickup = mo.bPickup, thru = mo.bThruActors;
		mo.bPickup = false;	// the probes call CheckPosition, which would collect an item they overlap
		mo.bThruActors = true;	// and monsters must not change the spot
		int found = -1, firstFit = -1;
		double firstFloor = 0;
		isClear = false;
		crowded = 0;
		for (pickNumber = 1; pickNumber <= tries && !isClear; pickNumber++)
		{
			seed = seed * 1664525 + 1013904223;
			int node = reachList[(seed >>> 8) % reachList.Size()];
			if (!Fits(mo, node)) continue;
			if (firstFit < 0) { firstFit = node; firstFloor = fitFloor; }
			if (Clear((nx[node], ny[node], fitFloor), mo.Height)) { found = node; isClear = true; }
			else crowded++;
		}
		pickNumber--;
		if (found < 0 && firstFit >= 0) { found = firstFit; fitFloor = firstFloor; }	// no clear pick: the first that fits
		mo.bPickup = pickup;
		mo.bThruActors = thru;
		if (found < 0)
		{
			mo.SetOrigin(home, false);
			mo.UpdateWaterLevel(false);	// the probes left it measured somewhere else
		}
		return found;
	}

	// The body stands on the node's floor (within a step), has room up to its height, and is not in water.
	bool Fits(Actor mo, int node)
	{
		Vector2 xy = (nx[node], ny[node]);
		double z = nf[node];
		if (!level.IsPointInLevel((xy, z + 1))) return false;
		mo.SetOrigin((xy, z), false);
		FCheckPosition tm;
		if (!mo.CheckPosition(xy, false, tm) || abs(tm.floorz - z) > mo.MaxStepHeight || tm.ceilingz - tm.floorz < mo.Height) return false;
		fitFloor = tm.floorz;
		mo.SetOrigin((xy, fitFloor), false);
		FCheckPosition at;
		if (!mo.CheckPosition(xy, false, at) || abs(at.floorz - fitFloor) > 0.5 || at.ceilingz - fitFloor < mo.Height) return false;
		mo.UpdateWaterLevel(false);
		return mo.waterlevel == 0;
	}
}
