version "4.14"

// Test only: monsters in doorways (tools/door_push/run_door_push.py). Enters Privateer's Hold by the town door (paired),
// or starts on a converted MAP01 (solo), removes the dungeon's own monsters, picks doors with standing room on both
// sides, and for each monster class puts one (dormant, so it stands still) in the doorway:
//   walk  door open, monster across the doorway, the player walks through it with real movement input
//   close door open, monster across the doorway, the door is closed
//   open  door shut, monster in the swing just in front of the leaf, the door is opened
// Prints DPCASE lines, DPRESULT and DPDONE.

class DPPresser : Thinker
{
	int forward;
	override void Tick() { if (forward) players[0].cmd.forwardmove = forward; }
}

class DPHarness : EventHandler
{
	static const double DOORDATA[] = { @DOOR@ };
	static const String KINDS[] = { @KINDS@ };
	const DOORS = 3;
	const CASE_TICS = 35 * 5;

	int phase, timer, passed, failed, skipped, doorIndex, kindIndex, caseIndex;
	bool done;
	Array<DFDoor> picked;
	Array<double> pickedSide;	// a side (+1/-1 along the door's Normal) with standing room for the player
	Actor mon;
	DPPresser presser;
	vector2 startAt;


	// The door's closed-pose frame, computed here so the test does not lean on the code it tests.
	static vector2 HNormal(DFDoor d) { double c = cos(d.closedAngle), s = sin(d.closedAngle); return d.leafAlongY ? (c, s) : (-s, c); }
	static vector2 HLocal(DFDoor d, vector2 p)	// x along the leaf, y across its line
	{
		vector2 v = p - (d.pivotX, d.pivotY);
		double c = cos(d.closedAngle), s = sin(d.closedAngle);
		double lx = v.x * c + v.y * s, ly = v.y * c - v.x * s;
		return d.leafAlongY ? (ly, lx - d.rowY) : (lx, ly - d.rowY);
	}
	static double HLow(DFDoor d) { return d.linkX[0] - d.linkRadius; }
	static double HHigh(DFDoor d) { return d.linkX[d.linkX.Size() - 1] + d.linkRadius; }
	static double HSwing(DFDoor d)
	{
		vector2 a = d.ToWorld(d.centerX, d.centerY, d.closedAngle), b = d.ToWorld(d.centerX, d.centerY, d.closedAngle + 10 * d.swingDir);
		return (b - a) dot HNormal(d) >= 0 ? 1 : -1;
	}
	static bool HIn(DFDoor d, Actor t)	// the body across the leaf's line, within the opening
	{
		vector2 l = HLocal(d, t.pos.xy);
		return l.x > HLow(d) && l.x < HHigh(d) && abs(l.y) < t.radius + d.linkRadius;
	}

	void Finish()
	{
		Console.Printf("DPRESULT passed=%d failed=%d skipped=%d", passed, failed, skipped);
		Console.Printf("DPDONE %s", failed == 0 && passed > 0 ? "passed" : "failed");
		done = true;
	}

	void Report(bool ok, String what)
	{
		if (ok) passed++; else failed++;
		Console.Printf("DPCASE %s %s", ok ? "pass" : "FAIL", what);
	}

	void RemoveMonsters()
	{
		Array<Actor> gone;
		let it = ThinkerIterator.Create("Actor");
		Actor mo;
		while (mo = Actor(it.Next()))
			if (mo.bISMONSTER && !mo.player && mo != mon && !(phase == 4 && (mo.pos.xy - spawnSpot).Length() < 128)) gone.Push(mo);
		foreach (g : gone) { g.ClearCounters(); g.Destroy(); }
	}

	void SetDoor(DFDoor d, bool open)
	{
		d.moving = 0; d.stalled = false; d.swung = open ? d.SWING : 0;
		d.Place(false); d.SetSightOpen(open); d.UpdateBlocking();
	}

	double Floor(DFDoor d) { return d.swingDir < 0 ? d.bottom : d.pivotZ; }	// as tools/dungeon_converter/door_check
	vector2 Middle(DFDoor d) { return d.ToWorld(d.centerX, d.centerY, d.closedAngle); }

	bool Fits(PlayerPawn p, vector2 at, double z)
	{
		p.SetOrigin((at, z), false);
		return p.TestMobjLocation();
	}

	// Doors where the player stands 56 units out on at least one side with the door open, and 56 out on the other side
	// is open floor too: so walking through is possible when the doorway is empty.
	void PickDoors(PlayerPawn p)
	{
		vector3 keep = p.pos;
		let it = ThinkerIterator.Create("DFDoor");
		DFDoor d;
		while ((d = DFDoor(it.Next())) && picked.Size() < DOORS)
		{
			if (d.solidWhenOpen || d.lockValue > 0 || d.links.Size() < 2) continue;
			SetDoor(d, true);
			vector2 mid = Middle(d), n = HNormal(d);
			double z = Floor(d);
			bool a = Fits(p, mid + n * 56, z), b = Fits(p, mid - n * 56, z), c = Fits(p, mid, z);
			SetDoor(d, false);
			if (!(a && b && c)) continue;
			bool far = true;
			foreach (q : picked) far &= (Middle(q) - mid).Length() > 256;
			if (!far) continue;
			picked.Push(d);
			pickedSide.Push(HSwing(d) > 0 ? -1 : 1);	// the player starts on the side the door does not swing to
		}
		p.SetOrigin(keep, false);
		Console.Printf("DPINFO picked %d doors", picked.Size());
	}

	String CaseName()
	{
		static const String names[] = { "walk", "close", "open" };
		vector2 mid = Middle(picked[doorIndex]);
		return String.Format("door %d (%.0f %.0f, opening %.0f wide) %s %s", doorIndex, mid.x, mid.y,
			HHigh(picked[doorIndex]) - HLow(picked[doorIndex]), names[caseIndex], mon ? mon.GetClassName() : 'none');
	}

	// Sets up the current case; false to skip it.
	bool StartCase(PlayerPawn p)
	{
		DFDoor d = picked[doorIndex];
		vector2 mid = Middle(d), n = HNormal(d);
		double side = pickedSide[doorIndex];
		SetDoor(d, caseIndex != 2);
		p.SetOrigin((mid + n * side * 56, Floor(d)), false);
		p.vel = (0, 0, 0);
		p.angle = atan2(-n.y * side, -n.x * side);
		startAt = p.pos.xy;
		// DRLA replaces a stock monster by a spawner that makes the real one a tic or two later; Spawning happens in
		// the doorway's middle, away from where anything else is, and the monster found there is the one tested.
		spawnSpot = mid;
		made = Actor.Spawn(KINDS[kindIndex], (mid, Floor(d)), ALLOW_REPLACE);
		return made != null;
	}

	Actor made;
	bool skippedFit;
	vector2 spawnSpot;

	// The monster the spawn made (itself, or what its spawner made), or null while waiting.
	Actor FindMade()
	{
		if (made)
		{
			String cls = made.GetClassName();
			if (made.bISMONSTER && made.health > 0 && made.bSOLID && cls.MakeLower().IndexOf("spawner") < 0) return made;
		}
		Actor best = null;
		double reach = 96;
		let it = ThinkerIterator.Create("Actor");
		Actor mo;
		while (mo = Actor(it.Next()))
		{
			if (!mo.bISMONSTER || mo.player || mo.health <= 0 || !mo.bSOLID) continue;
			double dist = (mo.pos.xy - spawnSpot).Length();
			if (dist < reach) { reach = dist; best = mo; }
		}
		return best;
	}

	// Puts the found monster on the case's spot and starts the case; false to skip it.
	bool PlaceCase(PlayerPawn p)
	{
		DFDoor d = picked[doorIndex];
		vector2 n = HNormal(d);
		vector2 at = spawnSpot;
		if (caseIndex == 2) at += n * HSwing(d) * (mon.DD_MoveRadius() + d.linkRadius + 1);	// just clear of the shut leaf, in its swing
		mon.SetOrigin((at, Floor(d)), false);
		mon.vel = (0, 0, 0);
		mon.bDORMANT = true;	// stands where it is put
		mon.bFRIENDLY = false;
		// Can it stand there in play? Monsters reach a doorway narrower than them only at their squeeze width.
		double keep = mon.radius;
		mon.A_SetSize(mon.DD_MoveRadius(), mon.height, false);
		bool fits = mon.TestMobjLocation();
		mon.A_SetSize(keep, mon.height, false);
		if (!fits)
		{
			Console.Printf("DPCASE skip %s: does not fit there even at its squeeze width (cannot stand there in play)", CaseName());
			skipped++; skippedFit = true;
			mon.ClearCounters(); mon.Destroy(); mon = null;
			return false;
		}
		Console.Printf("DPINFO start %s radius %.1f squeeze %.1f", CaseName(), mon.radius, mon.DD_MoveRadius());
		if (caseIndex == 1) d.ActionSet(false);
		if (caseIndex == 2) d.ActionSet(true);
		return true;
	}

	// The case's verdict once it is settled, or 0 while it runs.
	int CheckCase(PlayerPawn p)
	{
		DFDoor d = picked[doorIndex];
		double side = pickedSide[doorIndex];
		bool clear = mon && !HIn(d, mon);
		if (caseIndex == 0)
		{
			vector2 pl = HLocal(d, p.pos.xy);
			double across = pl.y;
			if (across * side < 0 && abs(across) > p.radius + d.linkRadius + 8) return 1;
		}
		if (caseIndex == 1 && d.IsShut()) return 1;
		if (caseIndex == 2 && d.IsFullyOpen()) return 1;
		return timer > CASE_TICS ? -1 : 0;
	}

	void EndCase(PlayerPawn p, bool ok)
	{
		DFDoor d = picked[doorIndex];
		vector2 l = mon ? HLocal(d, mon.pos.xy) : (0, 0);
		vector2 pl = HLocal(d, p.pos.xy);
		Report(ok, String.Format("%s after %.1f s; monster at across %.1f along %.1f (opening %.0f..%.0f), in doorway %d, door swung %.0f, player across %.1f",
			CaseName(), timer / 35.0, l.y, l.x, HLow(d), HHigh(d), mon && HIn(d, mon), d.swung, pl.y));
		presser.forward = 0;
		if (mon) { mon.ClearCounters(); mon.Destroy(); mon = null; }
		SetDoor(d, false);
	}

	bool Advance()
	{
		if (++caseIndex < 3) return true;
		caseIndex = 0;
		if (++kindIndex < KINDS.Size()) return true;
		kindIndex = 0;
		return ++doorIndex < picked.Size();
	}

	override void WorldTick()
	{
		if (done || !playeringame[0] || !players[0].mo) return;
		let p = players[0].mo;
		p.bNOTARGET = true;
		p.player.cheats |= CF_GODMODE;
		bool inside = level.MapName.Left(3) ~== "DDS" || level.MapName ~== "MAP01";
		if (!presser) { presser = new("DPPresser"); presser.ChangeStatNum(Thinker.STAT_USER); }
		timer++;
		if (inside && phase >= 1) RemoveMonsters();
		if (phase == 3 && mon) mon.tics = -1;	// holds its state: stands still, as a monster wedged in a doorway does (dormant DRLA monsters still wander)
		if (phase == 3 && caseIndex == 0)	// walk through at walking speed; movement and collision are the engine's own
		{
			vector2 n = HNormal(picked[doorIndex]);
			p.vel.xy = -n * pickedSide[doorIndex] * 6;
		}
		switch (phase)
		{
		case 0: // Enter the dungeon by the town door (paired); a solo run starts inside.
		{
			if (inside) { phase = 1; timer = 0; break; }
			if (level.maptime < 8 || CVar.FindCVar("dd_sync_df_phase").GetInt() != 3) break;
			vector3 tdoor = (DOORDATA[0], DOORDATA[1], DOORDATA[2]);
			vector2 normal = (DOORDATA[3], DOORDATA[4]);
			p.SetOrigin((tdoor.xy + normal * 48, tdoor.z), false);
			p.vel = (0, 0, 0);
			p.angle = atan2(-normal.y, -normal.x);
			if (timer < 12) break;
			CVar.FindCVar("dd_tm_use").SetInt(1);
			phase = 1; timer = 0;
			break;
		}
		case 1: // Let the arrival settle (encounters spawn and are removed), then pick the doors.
			if (timer < 35 * 6) break;
			PickDoors(p);
			if (!picked.Size()) { Report(false, "no door with standing room on both sides"); Finish(); break; }
			phase = 2; timer = 0;
			break;
		case 2: // Start a case.
			if (timer < 5) break;
			timer = 0;
			if (StartCase(p)) { phase = 4; break; }
			if (!Advance()) Finish();
			break;
		case 4: // Wait for the real monster, then place it and start the case.
			skippedFit = false;
			mon = timer >= 3 ? FindMade() : null;
			if (!mon && timer < 20) break;
			timer = 0;
			if (mon && PlaceCase(p)) { phase = 3; break; }
			if (!mon && !skippedFit) { Console.Printf("DPCASE skip %s: the spawn made no monster", CaseName()); skipped++; }
			if (Advance()) phase = 2; else Finish();
			break;
		case 3: // Run it.
		{
			int verdict = CheckCase(p);
			if (verdict == 0) break;
			EndCase(p, verdict > 0);
			timer = 0;
			if (Advance()) phase = 2; else Finish();
			break;
		}
		}
		if (!done && phase < 2 && timer > 35 * 60) { Report(false, String.Format("stuck in phase %d", phase)); Finish(); }
	}
}
