// Test only (tools/magic/crowd.py): does nothing unless "+set dd_crowdtest 1". Runs seven steps of spells on enemies
// against a DRLA pack (DoomImp and ZombieMan, replaced by DRLA's): each step spawns a fresh pack around the player (step 5
// ahead of the player; steps 6 and 7, for touch, one ahead and one behind), sends the cast key after a second (Daggerfall's test arms the spell), pokes the
// monsters as the step needs, logs what it sees, and removes the pack. The player is in god mode. Monster tids are
// their distance in metres (and 100 + distance ahead), so the log says which is which.
class DoomerfallCrowdTestRank : Inventory	// 2: stands in for a titan or quest foe (DoomerfallCrowdHold.Rank)
{
	Default { Inventory.MaxAmount 2; }
}

class DoomerfallCrowdTest : StaticEventHandler
{
	int step, stepAt, casts;
	Array<Actor> pack;
	Array<double> startX, startY;
	Array<int> wantTid;
	Array<double> wantX, wantY;
	DoomerfallCrowdWallTest walls;

	override void WorldTick()
	{
		let on = CVar.FindCVar("dd_crowdtest");
		if (on && on.GetInt() == 2 && level.maptime == 50 && playeringame[consoleplayer]) { RankProbe(players[consoleplayer].mo); return; }
		if (on && on.GetInt() == 3 && playeringame[consoleplayer]) { if (!walls) walls = new("DoomerfallCrowdWallTest"); walls.Tick(); return; }	// DoomerfallCrowdWallTest.zs
		if (!on || on.GetInt() != 1 || !playeringame[consoleplayer] || Actor.DD_SheetValue(2) != 1) return;
		let mo = players[consoleplayer].mo;
		if (!mo) return;
		mo.player.cheats |= CF_GODMODE;
		if (step == 0 && level.maptime < 35 * 20) return;	// Daggerfall's test prepares first
		int t = level.maptime - stepAt;
		if (step == 0 || t >= 35 * 14) { NextStep(mo); return; }
		if (t == 3) Adopt(mo);
		if (t == 35) EventHandler.SendNetworkEvent("df_cast");
		if (Actor.DD_SheetValue(210) != casts) { casts = Actor.DD_SheetValue(210); for (int i = 0; i < pack.Size(); i++) if (pack[i]) pack[i].Activate(null); }
		Watch(mo, t);
	}

	void NextStep(PlayerPawn mo)
	{
		let it = ThinkerIterator.Create("Actor", Thinker.STAT_DEFAULT);
		Actor old;
		while (old = Actor(it.Next())) if (old.bIsMonster && old.tid > 0 && old.tid < 130) old.Destroy();
		pack.Clear(); startX.Clear(); startY.Clear(); wantTid.Clear(); wantX.Clear(); wantY.Clear();
		casts = Actor.DD_SheetValue(210);
		step++;
		stepAt = level.maptime;
		if (step > 7) { if (step == 8) DDLog.Debug("DFCCTEST done"); return; }
		DDLog.Debug(String.Format("DFCCTEST step %d", step));
		if (step <= 4)
		{
			static const int dist[] = { 3, 4, 5, 6, 7, 8, 9, 16 };	// 16 m on a diagonal is still past 10 m by Doom's square splash distance
			for (int i = 0; i < 8; i++) Place(mo, dist[i], dist[i], mo.angle + 45 * i, i % 2 ? "DoomImp" : "ZombieMan");
		}
		else if (step >= 6)
		{
			// Touch Paralyze (1 nearest within 2 m). Step 6: one 1.5 m ahead, in punch reach; step 7 (the key recasts):
			// one 3.8 m ahead, past reach. Each has one 1.3 m behind, nearer the player, which a cast on the player takes.
			mo.pitch = 0;
			Place(mo, step == 6 ? 1.5 : 3.8, step == 6 ? 122 : 124, mo.angle, "ZombieMan");
			Place(mo, 1.3, step == 6 ? 123 : 125, mo.angle + 180, "ZombieMan");
		}
		else
		{
			// 15 m ahead; the bolt hits the nearest. Distances from that point: 0, 1, 2 (on the line), 6 aside.
			static const int ahead[] = { 15, 16, 17, 15 };
			static const int aside[] = { 0, 0, 0, 6 };
			for (int i = 0; i < 4; i++)
			{
				double a = mo.angle + (aside[i] ? atan2(aside[i], ahead[i]) : 0);
				Place(mo, sqrt(ahead[i] * ahead[i] + aside[i] * aside[i]), 100 + ahead[i] + aside[i], a, "ZombieMan");
			}
		}
	}

	void Place(PlayerPawn mo, double metres, int tid, double angle, Class<Actor> cls)
	{
		double r = metres * DoomerfallRules.UnitsPerMetre;
		Vector3 at = mo.Vec3Angle(r, angle);
		Actor.Spawn(cls, (at.xy, mo.floorz), ALLOW_REPLACE);	// DRLA's replacement spawner makes the monster a tic later
		wantTid.Push(tid); wantX.Push(at.x); wantY.Push(at.y);
	}

	// The monsters DRLA's spawners made: tid, marks, and held still (deactivated) until the cast lands.
	void Adopt(PlayerPawn mo)
	{
		for (int k = 0; k < wantTid.Size(); k++)
		{
			Actor a = null;
			double best = 96;
			let it = ThinkerIterator.Create("Actor", Thinker.STAT_DEFAULT);
			Actor m;
			while (m = Actor(it.Next()))
			{
				if (!m.bIsMonster || m.health <= 0 || m.tid) continue;
				double d = (m.pos.xy - (wantX[k], wantY[k])).Length();
				if (d < best) { best = d; a = m; }
			}
			if (!a) { DDLog.Debug(String.Format("DFCCTEST no monster for tid %d", wantTid[k])); continue; }
			int tid = wantTid[k];
			a.ChangeTid(tid);
			a.angle = a.AngleTo(mo);
			if (tid == 3) a.bBoss = true;											// a boss: half the seconds
			if (tid == 4) a.GiveInventory("DoomerfallCrowdTestRank", 2);			// a titan or quest foe: immune
			a.Deactivate(null);
			pack.Push(a); startX.Push(a.pos.x); startY.Push(a.pos.y);
			DDLog.Debug(String.Format("DFCCTEST placed tid %d %s at %.1f m%s", tid, a.GetClassName(), mo.Distance3D(a) / DoomerfallRules.UnitsPerMetre,
				mo.CheckSight(a) ? "" : " (no sight)"));
		}
	}

	// "+set dd_crowdtest 2" with the encounter placer's test (-ddenctest, tools/magic/crowd_rank.py): no Daggerfall. After
	// the placer has placed a dungeon's mooks, every placed monster's real rank (Actor.DD_SpellRank) is logged, then a
	// Paralyze (4 s) is cast at each titan or quest foe (rank 2: tids 9000+), one pack leader (rank 1: tid 9100) and one
	// mook (rank 0: tid 9200), radius 1 m, so each cast's nearest is that monster.
	void RankProbe(PlayerPawn mo)
	{
		if (!mo) return;
		int count[3];
		Array<Actor> probe;
		Actor leader, mook;
		let it = ThinkerIterator.Create("Actor", Thinker.STAT_DEFAULT);
		Actor a;
		while (a = Actor(it.Next()))
		{
			if (!a.bIsMonster || a.health <= 0 || a.player) continue;
			int r = clamp(a.DD_SpellRank(), 0, 2);
			count[r]++;
			if (mo.Distance2D(a) < 64) DDLog.Debug(String.Format("DFCCRANK by the player start: %s rank %d", a.GetClassName(), r));	// where -ddenctestquest puts the quest foe
			if (r == 2)
			{
				a.ChangeTid(9000 + probe.Size());
				probe.Push(a);
				DDLog.Debug(String.Format("DFCCRANK rank 2 tid %d %s at %.0f,%.0f boss %d", a.tid, a.GetClassName(), a.pos.x, a.pos.y, a.bBoss));
			}
			else if (r == 1 && !leader && !a.bBoss) { leader = a; a.ChangeTid(9100); }
			else if (r == 0 && !mook && !a.bBoss) { mook = a; a.ChangeTid(9200); }
		}
		DDLog.Debug(String.Format("DFCCRANK counts: rank 0 %d, rank 1 %d, rank 2 %d", count[0], count[1], count[2]));
		if (leader) probe.Push(leader);
		if (mook) probe.Push(mook);
		for (int i = 0; i < probe.Size(); i++)
		{
			let p = probe[i];
			DDLog.Debug(String.Format("DFCCRANK cast at tid %d %s", p.tid, p.GetClassName()));
			DoomerfallCrowdHold.Cast(mo, p.pos + (0, 0, p.height / 2), DoomerfallCrowdHold.Paralyze, 1, 4, 1);
		}
		DDLog.Debug("DFCCRANK done");
	}

	Actor Tid(int tid)
	{
		for (int i = 0; i < pack.Size(); i++) if (pack[i] && pack[i].tid == tid) return pack[i];
		return null;
	}

	static bool Has(Actor a, int effect)
	{
		let h = a ? DoomerfallCrowdHold(a.FindInventory("DoomerfallCrowdHold")) : null;
		return h && h.left[effect] > 0;
	}

	void Watch(PlayerPawn mo, int t)
	{
		if (step == 1)
		{
			// The player hurts a paralyzed one: it stays paralyzed. Paralyzed ones never move.
			if (t == 35 * 2) { let a = Tid(5); if (a) { a.DamageMobj(mo, mo, 1, 'None'); DDLog.Debug(String.Format("DFCCTEST player hurt tid 5, paralyzed %d", Has(a, 0))); } }
			for (int i = 0; i < pack.Size(); i++)
			{
				let a = pack[i];
				if (a && Has(a, 0) && (abs(a.pos.x - startX[i]) > 1 || abs(a.pos.y - startY[i]) > 1))
					DDLog.Debug(String.Format("DFCCTEST paralyzed tid %d moved", a.tid));
			}
			if (t == 35 * 3) for (int i = 0; i < pack.Size(); i++) if (pack[i]) DDLog.Debug(String.Format("DFCCTEST at 3 s tid %d paralyzed %d", pack[i].tid, Has(pack[i], 0)));
		}
		else if (step == 2)
		{
			// Missiles from silenced monsters that survive their first tic.
			let it = ThinkerIterator.Create("Actor", Thinker.STAT_DEFAULT);
			Actor m;
			while (m = Actor(it.Next()))
				if (m.bMissile && m.target && !m.target.player && m.target.tid > 0 && m.target.tid < 100 && m.GetAge() == 1)
					DDLog.Debug(String.Format("DFCCTEST missile %s from tid %d silenced %d", m.GetClassName(), m.target.tid, Has(m.target, 1)));
		}
		else if (step == 3)
		{
			// The player hits one pacified monster; a monster hits another. Only the first wakes.
			if (t == 35 * 3)
			{
				let a = Tid(5), b = Tid(6), c = Tid(8);
				if (a) a.DamageMobj(mo, mo, 1, 'None');
				if (b && c) b.DamageMobj(c, c, 1, 'None');
				DDLog.Debug(String.Format("DFCCTEST pacify hits: tid 5 by player pacified %d, tid 6 by tid 8 pacified %d", Has(a, 2), Has(b, 2)));
			}
		}
		else if (step == 4)
		{
			// A charmed monster never targets the player; its pack's hit keeps it charmed, the player's damage ends it.
			for (int i = 0; i < pack.Size(); i++)
				if (pack[i] && Has(pack[i], 3) && pack[i].target && pack[i].target.player)
					DDLog.Debug(String.Format("DFCCTEST charmed tid %d targets the player", pack[i].tid));
			if (t == 50) { let a = Tid(6), b = Tid(7); if (a && b) { a.DamageMobj(b, b, 1, 'None'); DDLog.Debug(String.Format("DFCCTEST pack hit charmed tid 6: charmed %d", Has(a, 3))); } }
			if (t == 70) { let a = Tid(6); if (a) { a.DamageMobj(mo, mo, 1, 'None'); DDLog.Debug(String.Format("DFCCTEST player hurt charmed tid 6: charmed %d", Has(a, 3))); } }
			if (t % 35 == 0) for (int i = 0; i < pack.Size(); i++) if (pack[i] && Has(pack[i], 3))
				DDLog.Debug(String.Format("DFCCTEST charmed tid %d target tid %d player %d", pack[i].tid, pack[i].target ? pack[i].target.tid : -1, pack[i].target && pack[i].target.player));
		}
	}
}
