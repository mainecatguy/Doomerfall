version "4.10"

// The owner's two exact-shape examples, run by owner_examples.py on a converted dungeon (test only). Prints
// "OE <name> PASS|FAIL|INFO <detail>", then OEDONE.
//  drop: "jump off a high ramp into the open area below". Every two-sided line with a solid 3D-floor top on one side
//        and open air at least 64 below it on the other gets a body of the player's size on the top, 20 units in; it
//        is pushed across the line at running speed with real physics and must cross and land lower.
//  lift: "ride a lever platform up and step onto the ledge beside it". The player stands on each vertical moving
//        object (DFACTIONS) at its low end, it is sent up, the player must be carried, then walks to the nearest
//        floor beside the top within a step of the deck and must stand on it.

class OEProbe : Actor
{
	Default { Radius 16; Height 56; MaxStepHeight 24; -SOLID; +DONTSPLASH; +NOTELEPORT; +NOBLOCKMONST; }
	States { Spawn: TNT1 A -1; Stop; }
	vector2 dir, lineMid;
	double startZ, lowZ;
	int line;
	bool ramp, retry;
}

class OEHandler : EventHandler
{
	DFActionHandler sys;
	Array<OEProbe> probes;
	Array<int> lifts;
	int stage, wait, passed, failed, liftAt, pushTics, dropTics, rimTics, dropOk, dropPass;
	bool finished;
	vector2 push, target;
	double mark, deckZ, ledgeZ;

	PlayerPawn Pawn() { return PlayerPawn(players[consoleplayer].mo); }

	void Report(String name, int ok, String detail = "")
	{
		if (ok == 1) passed++; else if (ok == 0) failed++;
		Console.Printf("OE %s %s %s", name, ok == 1 ? "PASS" : ok == 0 ? "FAIL" : "INFO", detail);
	}

	void Put(PlayerPawn p, vector3 at)
	{
		p.SetOrigin(at, false);
		p.vel = (0, 0, 0);
		p.FindFloorCeiling();
		p.player.viewz = p.pos.z + p.player.viewheight;
	}

	void Finish()
	{
		finished = true;
		Console.Printf("OEDONE passed %d failed %d", passed, failed);
		level.ExitLevel(0, false);
	}

	// Drop candidates: one body per qualifying line side.
	void SpawnDrops()
	{
		let p = Pawn();
		int ramps = 0;
		for (int i = 0; i < level.lines.Size() && probes.Size() < 600; i++)
		{
			let l = level.lines[i];
			if (!l.backsector || l.delta.Length() < 24) continue;
			vector2 mid = l.v1.p + l.delta / 2;
			vector2 n = (l.delta.y, -l.delta.x) / l.delta.Length(); // towards the front side
			for (int side = 0; side < 2; side++)
			{
				Sector top = side == 0 ? l.frontsector : l.backsector;
				vector2 into = side == 0 ? n : -n;
				vector2 a = mid + into * 20, b = mid - into * 40;
				Sector under = level.PointInSector(b);
				for (int f = 0; f < top.Get3DFloorCount(); f++)
				{
					let ff = top.Get3DFloor(f);
					if (!(ff.flags & F3DFloor.FF_EXISTS) || !(ff.flags & F3DFloor.FF_SOLID)) continue;
					double tz = ff.top.ZAtPoint(a);
					double low = under.NextLowestFloorAt(b.x, b.y, tz);
					if (tz - low < 64) continue;
					double ceil = under.NextHighestCeilingAt(b.x, b.y, low, low + 1);
					if (ceil < tz + p.height) continue; // the air below must reach up past the body on the top
					let o = OEProbe(Actor.Spawn("OEProbe", (a.x, a.y, tz)));
					o.A_SetSize(p.radius, p.height);
					o.FindFloorCeiling();
					if (abs(o.floorz - tz) > 1 || o.ceilingz - o.floorz < o.height || !o.TestMobjLocation()) { o.Destroy(); continue; }
					o.dir = -into; o.lineMid = mid; o.startZ = tz; o.lowZ = low; o.line = i;
					o.ramp = abs(ff.top.Normal.z) < 0.999; // a slab's top is its model's ceiling plane, normal pointing down
					if (o.ramp) ramps++;
					probes.Push(o);
				}
			}
		}
		Report("drop-candidates", -1, String.Format("%d bodies on high edges (%d on sloped tops)", probes.Size(), ramps));
	}

	void ScoreDrops()
	{
		int ok = 0, okRamp = 0, ramps = 0, shown = 0;
		foreach (o : probes)
		{
			if (!o || (dropPass == 1 && !o.retry)) continue;
			double crossed = (o.pos.xy - o.lineMid) dot o.dir;
			bool good = crossed > o.radius && o.pos.z <= o.startZ - 48;
			if (o.ramp) ramps++;
			if (good) { ok++; if (o.ramp) okRamp++; o.Destroy(); continue; }
			o.retry = true;
			if (dropPass == 0) { o.SetOrigin((o.lineMid - o.dir * 20, o.startZ), false); o.vel = (0, 0, 0); continue; }
			if (shown++ < 20)
				Console.Printf("OE drop-fail line %d at %.0f,%.0f top %.0f below %.0f: ended %.0f,%.0f,%.0f crossed %.0f%s", o.line,
					o.lineMid.x, o.lineMid.y, o.startZ, o.lowZ, o.pos.x, o.pos.y, o.pos.z, crossed, o.ramp ? " (sloped)" : "");
		}
		Report(dropPass == 0 ? "drop-walk" : "drop-jump", -1, String.Format("%d bodies %s off and landed lower (sloped tops %d)", ok, dropPass == 0 ? "walked" : "jumped", okRamp));
		dropOk += ok;
		if (dropPass++ == 0) return;
		// Second try for the rest, 48 above the top with gravity off: crossing from there means a raised rim at the edge
		// (real geometry, higher than a jump), not a wall at every height.
		foreach (o : probes) if (o && o.retry) { o.SetZ(o.startZ + 48); o.bNoGravity = true; o.SetOrigin((o.lineMid - o.dir * 20, o.startZ + 48), false); }
	}

	void ScoreRims()
	{
		int rims = 0, walls = 0, shown = 0;
		foreach (o : probes)
		{
			if (!o || !o.retry) continue;
			double crossed = (o.pos.xy - o.lineMid) dot o.dir;
			if (crossed > o.radius) { rims++; continue; }
			walls++;
			if (shown++ < 20) Console.Printf("OE drop-wall line %d at %.0f,%.0f top %.0f towards %.2f,%.2f: blocked even 48 above the top", o.line, o.lineMid.x, o.lineMid.y, o.startZ, o.dir.x, o.dir.y);
		}
		Report("drop-rim", -1, String.Format("%d edges have a rim between a jump and 48 above the top (crossed from above)", rims));
		Report("drop", walls == 0 && dropOk > 0 ? 1 : 0, String.Format("%d walked or jumped off, %d behind a raised rim, %d blocked at every tried height", dropOk, rims, walls));
	}

	// The deck: the highest cell layer holding at least half as many cells as the fullest layer (as action_check).
	vector2 centre; // set by Deck
	double Deck(DFAction a)
	{
		Map<int, int> layers;
		int most = 0;
		foreach (c : a.cells)
		{
			int key = int(c.lz);
			int count = layers.CheckKey(key) ? layers.Get(key) + 1 : 1;
			layers.Insert(key, count);
			most = max(most, count);
		}
		int deck = -100000;
		foreach (c : a.cells) if (layers.Get(int(c.lz)) * 2 >= most) deck = max(deck, int(c.lz));
		double sx = 0, sy = 0, sz = 0;
		int n = 0;
		foreach (c : a.cells) if (int(c.lz) == deck) { sx += c.pos.x; sy += c.pos.y; sz = c.pos.z + c.height; n++; }
		centre = n > 0 ? (sx / n, sy / n) : (0, 0);
		return n > 0 ? sz : -100000;
	}

	bool OverMover(DFAction a, vector2 q, double r)
	{
		foreach (c : a.cells) if (abs(c.pos.x - q.x) < c.radius + r && abs(c.pos.y - q.y) < c.radius + r) return true;
		return false;
	}

	override void WorldTick()
	{
		if (finished || level.time < 10) return;
		let p = Pawn();
		if (pushTics > 0) { pushTics--; p.vel.x = push.x; p.vel.y = push.y; }
		if (dropTics > 0)
		{
			// "Jump off the ramp": a player's jump (JumpZ, 8 by default) at the start of the run, so a lip at the edge
			// lower than a jump (Scourg Barrow's 1344 walkways have a 29-unit one in the model) is cleared as in play.
			foreach (o : probes) if (o && (dropPass == 0 || o.retry)) { o.vel.x = o.dir.x * 8; o.vel.y = o.dir.y * 8; if (dropTics == 12 && dropPass == 1) o.vel.z = p.JumpZ; }
			dropTics--;
		}
		if (rimTics > 0) { rimTics--; foreach (o : probes) if (o && o.retry) { o.vel.x = o.dir.x * 8; o.vel.y = o.dir.y * 8; o.vel.z = 0; } }
		if (wait > 0) { wait--; return; }
		switch (stage)
		{
		case 0:
			sys = DFActionHandler(EventHandler.Find("DFActionHandler"));
			if (sys) foreach (a : sys.actions) if (a.cells.Size() > 0 && abs(a.travel.z) >= 32) { a.rate *= 6; lifts.Push(a.id); }
			Report("lift-candidates", -1, String.Format("%d vertical moving objects", lifts.Size()));
			SpawnDrops();
			stage = 1; dropTics = 12; wait = 12 + 40;
			break;
		case 1:
			ScoreDrops();
			if (dropPass == 1) { dropTics = 12; wait = 12 + 40; break; }
			stage = 6; rimTics = 10; wait = 12;
			break;
		case 6:
			ScoreRims();
			stage = 2;
			break;
		case 2: // next lift: send it to its low end
		{
			if (liftAt >= lifts.Size()) { Finish(); return; }
			let a = sys.actions[lifts[liftAt]];
			int low = a.travel.z > 0 ? DFAction.AT_START : DFAction.AT_END;
			if (a.phase != low) a.Receive(p, DFAction.FROM_ACTION);
			wait = int(1 / a.rate) + 6; stage = 3;
			break;
		}
		case 3: // stand on the deck and send it up
		{
			let a = sys.actions[lifts[liftAt]];
			deckZ = Deck(a);
			vector2 c = centre;
			Put(p, (c.x, c.y, deckZ));
			p.SetZ(deckZ);
			if (!p.TestMobjLocation()) { Report(String.Format("lift-%d", a.id), -1, String.Format("no room for the player on the deck at %.0f,%.0f,%.0f", c.x, c.y, deckZ)); liftAt++; stage = 2; break; }
			mark = p.pos.z;
			a.Receive(p, DFAction.FROM_ACTION);
			wait = int(1 / a.rate) + 8; stage = 4;
			break;
		}
		case 4: // carried to the top? then find the nearest ledge beside it
		{
			let a = sys.actions[lifts[liftAt]];
			double rose = p.pos.z - mark;
			Report(String.Format("lift-%d-ride", a.id), abs(rose - abs(a.travel.z)) < 3 ? 1 : 0, String.Format("rose %.1f of %.1f", rose, abs(a.travel.z)));
			deckZ = Deck(a);
			vector3 at = p.pos;
			double best = 1e9;
			for (int k = 0; k < 16; k++)
			{
				vector2 d = (cos(k * 22.5), sin(k * 22.5));
				for (double dist = 8; dist <= 160; dist += 4)
				{
					vector2 q = at.xy + d * dist;
					if (OverMover(a, q, p.radius)) continue;
					Put(p, (q.x, q.y, deckZ + 8));
					if (abs(p.floorz - deckZ) <= 24 && p.ceilingz - p.floorz >= p.height)
					{
						p.SetZ(p.floorz);
						if (p.TestMobjLocation() && dist < best) { best = dist; target = q; ledgeZ = p.floorz; }
					}
					break; // the first spot off the deck in this direction decides it
				}
			}
			Put(p, at);
			if (best > 1e8) { Report(String.Format("lift-%d-ledge", a.id), -1, "no floor within a step beside the top"); liftAt++; stage = 2; break; }
			vector2 go = (target - at.xy).Unit();
			push = go * 8; pushTics = int(best / 8) + 4;
			wait = pushTics + 12; stage = 5;
			break;
		}
		case 5:
		{
			let a = sys.actions[lifts[liftAt]];
			bool off = !OverMover(a, p.pos.xy, 0);
			Report(String.Format("lift-%d-ledge", a.id), off && abs(p.pos.z - ledgeZ) < 2 ? 1 : 0,
				String.Format("ledge at %.0f,%.0f floor %.0f (deck %.0f): player at %.0f,%.0f,%.0f", target.x, target.y, ledgeZ, deckZ, p.pos.x, p.pos.y, p.pos.z));
			liftAt++; stage = 2;
			break;
		}
		}
	}
}
