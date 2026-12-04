version "4.14"

// Monster attention in Privateer's Hold (monster_attention.py). Enters the dungeon by its town door, waits for the
// spawn to settle, logs every monster's awareness state (MACENSUS/MAMON), then probes sleeping monsters:
//   front: stand 160 units in front of one, facing it, for 2 s, and see whether it notices;
//   behind: stand 48 units behind one and hit it as a punch would (DamageMobj from the player, 'Melee'), then watch 3 s.
// The player is in god mode so nothing ends the run, but stays targetable.
class MAHarness : StaticEventHandler
{
	static const double DOORDATA[] = { @DOOR@ };
	const FRONT_PROBES = 6;
	const BEHIND_PROBES = 6;

	int phase, timer, probes, probeKind, watch;
	bool done;
	Actor probe;
	vector3 probeStart;
	Array<Actor> tried;

	static bool Asleep(Actor m) { return m.health > 0 && !m.target && m.InStateSequence(m.CurState, m.SpawnState); }

	static String Who(Actor a, Actor p)
	{
		if (!a) return "none";
		if (a == p) return "player";
		String s = a.GetClassName();
		return s;
	}

	static String Describe(Actor m, Actor p)
	{
		String st = "other";
		if (m.InStateSequence(m.CurState, m.SpawnState)) st = "spawn";
		else if (m.InStateSequence(m.CurState, m.SeeState)) st = "see";
		else if (m.MissileState && m.InStateSequence(m.CurState, m.MissileState)) st = "missile";
		else if (m.MeleeState && m.InStateSequence(m.CurState, m.MeleeState)) st = "melee";
		return String.Format("%s hp=%d/%d at %.0f,%.0f,%.0f ang=%.0f state=%s target=%s heard=%s tid=%d hate=%d hunt=%d nohate=%d ambush=%d friendly=%d allaround=%d dormant=%d light=%d dist=%.0f sight=%d thresh=%d",
			m.GetClassName(), m.health, m.SpawnHealth(), m.pos.x, m.pos.y, m.pos.z, m.angle, st,
			Who(m.target, p), Who(m.LastHeard, p),
			m.tid, m.TIDtoHate, m.bHuntPlayers, m.bNoHatePlayers, m.bAmbush, m.bFriendly, m.bLookAllAround, m.bDormant,
			m.CurSector.lightlevel, m.Distance3D(p), m.CheckSight(p, SF_IGNOREVISIBILITY), m.threshold);
	}

	void Census(String when, PlayerPawn p, bool each)
	{
		int total, asleep, hunting, hate, nohate, ambush, frozenish, east;
		let it = ThinkerIterator.Create("Actor");
		Actor m;
		while (m = Actor(it.Next()))
		{
			if (!m.bIsMonster || m.health <= 0) continue;
			total++;
			if (Asleep(m)) asleep++;
			if (m.target == p) hunting++;
			if (m.TIDtoHate) hate++;
			if (m.bNoHatePlayers) nohate++;
			if (m.bAmbush) ambush++;
			if (m.tics < 0) frozenish++;
			if (abs(Actor.DeltaAngle(m.angle, 0)) < 1) east++;
			if (each) Console.Printf("MAMON %s %s", when, Describe(m, p));
		}
		Console.Printf("MACENSUS %s maptime=%d monsters=%d asleep=%d hunting=%d tidtohate=%d nohateplayers=%d ambush=%d infinite_tics=%d facing_east=%d",
			when, level.maptime, total, asleep, hunting, hate, nohate, ambush, frozenish, east);
	}

	// The nearest sleeping monster not tried yet.
	Actor NextProbe(PlayerPawn p)
	{
		Actor best;
		double bestd = 1e9;
		let it = ThinkerIterator.Create("Actor");
		Actor m;
		while (m = Actor(it.Next()))
		{
			if (!m.bIsMonster || !Asleep(m) || tried.Find(m) < tried.Size()) continue;
			double d = m.Distance3D(p);
			if (d < bestd) { bestd = d; best = m; }
		}
		return best;
	}

	bool Place(PlayerPawn p, Actor m, double dist, bool behind)
	{
		vector2 dir = Actor.AngleToVector(m.angle, 1);
		if (behind) dir = -dir;
		vector3 old = p.pos;
		p.SetOrigin((m.pos.xy + dir * dist, m.pos.z), false);
		if (!p.TestMobjLocation() || !p.CheckSight(m, SF_IGNOREVISIBILITY)) { p.SetOrigin(old, false); return false; }
		p.vel = (0, 0, 0);
		p.angle = p.AngleTo(m);
		return true;
	}

	override void WorldTick()
	{
		if (done || !playeringame[0] || !players[0].mo) return;
		let p = players[0].mo;
		players[0].cheats |= CF_GODMODE;
		bool inside = level.MapName ~== "MAP01";
		timer++;
		if (timer > 35 * 60) { Console.Printf("MADONE timed out in phase %d", phase); done = true; return; }
		switch (phase)
		{
		case 0:
			if (inside || level.maptime < 70 || CVar.FindCVar("dd_sync_df_phase").GetInt() != 3) break;
			phase = 1; timer = 0;
			break;
		case 1:
			if (inside) { phase = 2; timer = 0; break; }
			{
				vector3 door = (DOORDATA[0], DOORDATA[1], DOORDATA[2]);
				vector2 normal = (DOORDATA[3], DOORDATA[4]);
				p.SetOrigin((door.xy + normal * 48, door.z), false);
				p.vel = (0, 0, 0);
				p.angle = atan2(-normal.y, -normal.x);
				if (timer == 31 || timer % 140 == 139) CVar.FindCVar("dd_tm_use").SetInt(1);
			}
			break;
		case 2: // Stand still at the entrance 5 s (playsim time), then the census.
			if (timer == 35) Census("entry+1s", p, false);
			if (timer == 175) { Census("entry+5s", p, true); phase = 4; timer = 0; }
			break;
		case 4: // A gunshot's noise at the entrance (what firing any weapon does: P_NoiseAlert), then 3 s.
			if (timer == 1)
			{
				if (CVar.FindCVar("ma_control").GetInt())
				{
					// Control: the same monsters without Civil War hate (Thing_Hate 0, 0, 3), as in a united dungeon.
					let it = ThinkerIterator.Create("Actor");
					Actor m;
					while (m = Actor(it.Next())) if (m.bIsMonster && m.health > 0) level.ExecuteSpecial(177, m, null, false, 0, 0, 3);
					Console.Printf("MANOISE control: hate cleared on every monster");
				}
				p.A_AlertMonsters();
				int heard;
				let it = ThinkerIterator.Create("Actor");
				Actor m;
				while (m = Actor(it.Next())) if (m.bIsMonster && m.health > 0 && m.LastHeard == p) heard++;
				Console.Printf("MANOISE shot at the entrance: %d monsters heard it", heard);
			}
			if (timer == 105)
			{
				int heard, woke, heardAsleep;
				let it = ThinkerIterator.Create("Actor");
				Actor m;
				while (m = Actor(it.Next()))
				{
					if (!m.bIsMonster || m.health <= 0 || m.LastHeard != p) continue;
					heard++;
					if (m.target == p || !m.InStateSequence(m.CurState, m.SpawnState)) woke++;
					else heardAsleep++;
				}
				Console.Printf("MANOISE after 3 s: heard %d, woke %d, heard but still asleep %d", heard, woke, heardAsleep);
				Census("after-noise", p, false);
				phase = 3; timer = 0; probeKind = 0;
			}
			break;
		case 3: // Probes.
			if (!probe)
			{
				if (probes >= (probeKind ? BEHIND_PROBES : FRONT_PROBES))
				{
					if (probeKind) { Census("end", p, false); Console.Printf("MADONE ok"); done = true; return; }
					probeKind = 1; probes = 0;
				}
				Actor m = NextProbe(p);
				if (!m) { Console.Printf("MAPROBE none left (%s)", probeKind ? "behind" : "front"); if (probeKind) { Census("end", p, false); Console.Printf("MADONE ok"); done = true; return; } probeKind = 1; probes = 0; break; }
				tried.Push(m);
				if (!Place(p, m, probeKind ? 48 : 160, probeKind == 1)) { Console.Printf("MAPROBE skip %s (no room or no sight)", m.GetClassName()); break; }
				probe = m; watch = 0; probes++;
				probeStart = m.pos;
				Console.Printf("MAPROBE %s start %s", probeKind ? "behind" : "front", Describe(m, p));
				if (probeKind) { int dealt = m.DamageMobj(p, p, 10, 'Melee'); Console.Printf("MAPROBE behind hit for %d", dealt); }
				break;
			}
			watch++;
			p.vel = (0, 0, 0);
			if (probe.health <= 0) { Console.Printf("MAPROBE died"); probe = null; break; }
			if (watch == 10 || watch == 35 || watch == 70 || (probeKind && watch == 105))
				Console.Printf("MAPROBE %s t=%d moved=%.0f %s", probeKind ? "behind" : "front", watch, (probe.pos - probeStart).Length(), Describe(probe, p));
			if (watch >= (probeKind ? 105 : 70))
			{
				Console.Printf("MAPROBE %s result %s", probeKind ? "behind" : "front", probe.target == p ? "NOTICED" : "IGNORED");
				probe = null;
			}
			break;
		}
	}
}
