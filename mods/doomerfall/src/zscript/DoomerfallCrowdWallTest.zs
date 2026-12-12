// Test only (tools/magic/crowd_walls.py): "+set dd_crowdtest 3" on DOOM.WAD E1M1, no Daggerfall. Crowd spells stop at
// walls (goal magic 09): Paralyze, the 2 nearest within 4 m, cast around the player, by touch and at range, next to a
// thin wall (x 2736-2752, between the big nukage room and the yard east of it) and a closed door (x 1536-1552, y -2560 to
// -2432). Each case has three monsters on the player's side (tids 201-203, 203 the farthest) and two behind the wall or
// door (211, 212) that are nearer the centre than 201 and 202, so the old rule (nearest centres, no sight) takes them.
// Last, a big monster (a Cacodemon, radius 31) whose edge is in range but whose middle is not, and a ZombieMan (radius
// 20) as far away whose edge is not. Each case logs "DFCCWALL case <name> affected <tids> want <tids> pass|FAIL".
class DoomerfallCrowdWallTest play
{
	int step, at, passed, failed;
	String want;

	void Tick()
	{
		let mo = players[consoleplayer].mo;
		if (!mo || level.maptime < 35 || step > 7) return;
		mo.player.cheats |= CF_GODMODE;
		if (step == 0 || level.maptime - at >= 45)
		{
			if (step > 0) Judge();
			step++;
			at = level.maptime;
			if (step <= 7) Begin(mo);
			else DDLog.Debug(String.Format("DFCCWALL done %d passed %d failed", passed, failed));
		}
	}

	void Begin(PlayerPawn mo)
	{
		Clear();
		// Each layout: the player for a self cast, for a touch (facing the wall or door at 36 units), for a range cast
		// (the bolt flies to the wall or door clear of the monsters), then the five monsters.
		static const double wall[] = { 2716, -3480,  2700, -3480,  2560, -3480,
			2690, -3560,  2630, -3410,  2620, -3560,  2776, -3480,  2776, -3530 };
		static const double door[] = { 1516, -2470,  1500, -2496,  1400, -2540,
			1494, -2540,  1440, -2480,  1380, -2500,  1576, -2470,  1576, -2520 };
		static const String kinds[] = { "self", "touch", "range" };
		if (step == 7)
		{
			Put(mo, 2400, -3380, 0);
			Monster("Cacodemon", 221, 2545, -3380);
			Monster("ZombieMan", 222, 2400, -3525);
			want = "221";
			Report("big monster edge", mo, mo.pos + (0, 0, mo.height / 2), 3);
			DoomerfallCrowdHold.Cast(mo, mo.pos + (0, 0, mo.height / 2), DoomerfallCrowdHold.Paralyze, 3, 3, 4);
			return;
		}
		bool isDoor = step > 3;
		int kind = (step - 1) % 3;
		double px, py, ang;
		if (isDoor) { px = door[kind * 2]; py = door[kind * 2 + 1]; }
		else { px = wall[kind * 2]; py = wall[kind * 2 + 1]; }
		// The range bolt flies to (2736, -3480) at the wall, or (1536, -2470) at the door.
		ang = kind < 2 ? 0 : isDoor ? atan2(-2470 - py, 1536 - px) : 0;
		Put(mo, px, py, ang);
		static const int tids[] = { 201, 202, 203, 211, 212 };
		for (int i = 0; i < 5; i++)
			Monster("ZombieMan", tids[i], isDoor ? door[6 + i * 2] : wall[6 + i * 2], isDoor ? door[7 + i * 2] : wall[7 + i * 2]);
		want = "201 202";
		String name = String.Format("%s %s", isDoor ? "door" : "wall", kinds[kind]);
		if (kind == 2)
		{
			let bolt = DoomerfallCrowdBolt(mo.SpawnPlayerMissile("DoomerfallCrowdBolt"));
			if (bolt) { bolt.fx[0] = 2; bolt.fx[1] = 3; bolt.fx[2] = 4; }
			DDLog.Debug(String.Format("DFCCWALL case %s: bolt fired at angle %.1f", name, ang));
			return;
		}
		Vector3 c = kind == 0 ? mo.pos + (0, 0, mo.height / 2) : DoomerfallTouch.Center(mo);
		Report(name, mo, c, 2);
		DoomerfallCrowdHold.Cast(mo, c, DoomerfallCrowdHold.Paralyze, 2, 3, 4);
	}

	void Put(PlayerPawn mo, double x, double y, double ang)
	{
		Sector s = level.PointInSector((x, y));
		mo.SetOrigin((x, y, s.floorplane.ZatPoint((x, y))), false);
		mo.vel = (0, 0, 0);
		mo.angle = ang;
		mo.pitch = 0;
		mo.player.vel = (0, 0);
	}

	void Monster(Class<Actor> cls, int tid, double x, double y)
	{
		Sector s = level.PointInSector((x, y));
		let a = Actor.Spawn(cls, (x, y, s.floorplane.ZatPoint((x, y))));
		if (!a) return;
		a.ChangeTid(tid);
		a.Deactivate(null);
		let mo = players[consoleplayer].mo;
		DDLog.Debug(String.Format("DFCCWALL placed tid %d %s at %.0f,%.0f sector %d floor %.0f fits %d sees the player %d",
			tid, a.GetClassName(), x, y, s.Index(), a.pos.z, a.TestMobjLocation(), a.CheckSight(mo, SF_IGNOREVISIBILITY)));
	}

	// What the old rule (nearest centres within the radius, no sight check) would take, for comparison.
	void Report(String name, PlayerPawn mo, Vector3 c, int n)
	{
		Array<Actor> got;
		Array<double> dist;
		for (int tid = 201; tid <= 222; tid++)
		{
			let a = Find(tid);
			if (!a) continue;
			double d = level.Vec3Diff(c, a.pos + (0, 0, a.height / 2)).Length();
			if (d > 4 * DoomerfallRules.UnitsPerMetre) continue;
			int i = dist.Size();
			while (i > 0 && dist[i - 1] > d) i--;
			got.Insert(i, a); dist.Insert(i, d);
		}
		String old = "";
		for (int i = 0; i < min(n, got.Size()); i++) old.AppendFormat("%s%d", i ? " " : "", got[i].tid);
		DDLog.Debug(String.Format("DFCCWALL case %s: centre %.0f,%.0f,%.0f, the old rule would take %s", name, c.x, c.y, c.z, old));
	}

	void Judge()
	{
		String got = "";
		for (int tid = 201; tid <= 222; tid++)
		{
			let a = Find(tid);
			let h = a ? DoomerfallCrowdHold(a.FindInventory("DoomerfallCrowdHold")) : null;
			if (h && h.left[DoomerfallCrowdHold.Paralyze] > 0) got.AppendFormat("%s%d", got.Length() ? " " : "", tid);
		}
		bool ok = got == want;
		if (ok) passed++; else failed++;
		DDLog.Debug(String.Format("DFCCWALL case %d affected %s want %s %s", step, got, want, ok ? "pass" : "FAIL"));
	}

	Actor Find(int tid)
	{
		let it = level.CreateActorIterator(tid);
		return it.Next();
	}

	void Clear()
	{
		for (int tid = 201; tid <= 222; tid++)
		{
			let a = Find(tid);
			if (a) a.Destroy();
		}
	}
}
