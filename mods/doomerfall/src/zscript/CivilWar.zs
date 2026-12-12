// Encounters, card 6: Civil War (design section 5.5 and appendix B of
// work/notes/20261123-205402-fractal-encounter-variety.md). No engine change: each Civil War mook gets its army's
// TID, its army's species (so species-filtered projectiles and splash hit the other army but spare teammates) and
// Thing_Hate (special 177) toward the other army's TID with type 3 (HUNT): it hunts the other army and is a normal
// enemy to the player, noticing them by sight and sound like any monster (owner, 2026-12-10: Civil War armies are
// normal enemies that also get distracted fighting each other; they have no stance that ignores the player).
// Monsters hating the same TID count as allies, so an army never infights. One DoomerfallCivilWar thinker per level
// counts both armies; when one is wiped out, the survivors' hate is cleared with Thing_Hate(0, 0, 3) and they fight
// only the player. TIDs, species, TIDtoHate, the hunt flag and this thinker are all saved with the level.
//
// dd_monsters.cpp calls Rig for every Civil War mook it spawns (or claims, for a spawner's monster).

class DoomerfallCivilWar : Thinker
{
	const TID_A = 31741;
	const TID_B = 31742;
	const CHECK_TICS = 35;
	const SETTLE_TICS = 70;  // after the last Rig, so spawner claims (up to 35 tics) land before the first count
	const HEAR_TICS = 4;     // how often sleeping hunters check what they heard (Hear); A_Look itself runs every 10 or so

	int wait;
	bool ended;
	int winner;              // -1 until the war ends, then the surviving army (or -1 when both died together)
	int riggedA, riggedB, unsafe, turned;
	int aliveA, aliveB;

	const HUNT = 3;          // Thing_Hate type: hunt the hated TID and the player alike

	static DoomerfallCivilWar Find()
	{
		let it = ThinkerIterator.Create("DoomerfallCivilWar", STAT_USER);
		return DoomerfallCivilWar(it.Next());
	}

	static DoomerfallCivilWar Get()
	{
		let w = Find();
		if (w) return w;
		w = new("DoomerfallCivilWar");
		w.ChangeStatNum(STAT_USER);
		w.winner = -1;
		w.wait = SETTLE_TICS;
		return w;
	}

	static int TidOf(int side) { return side ? TID_B : TID_A; }

	// Joins `a` to army `side` (0 or 1). `packed` comes from EncounterLeaders.Faction through dd_monsters.cpp: its low
	// 4 bits are the old hate type (always HUNT now, and ignored); a war key above them makes `a` a local war room's
	// half instead (LocalWar.zs).
	static void Rig(Actor a, int side, int packed)
	{
		if (!a || a.health <= 0 || (side != 0 && side != 1)) return;
		if (packed >> 4) { DoomerfallLocalWar.Rig(a, side, packed >> 4); return; }
		let w = Get();
		int own = TidOf(side), enemy = TidOf(1 - side);
		if (own == enemy) return;   // an army must never hate its own TID
		a.ChangeTid(own);
		a.A_SetSpecies(side ? 'DoomerfallArmyB' : 'DoomerfallArmyA');
		// After the war ended (a quest foe coming back later), a new arrival joins the survivors' side of things.
		if (w.ended) level.ExecuteSpecial(177, a, null, false, 0, 0, 3);
		else level.ExecuteSpecial(177, a, null, false, 0, enemy, HUNT);
		if (side) w.riggedB++; else w.riggedA++;
		if (!w.ended) w.wait = SETTLE_TICS;
		let pool = DoomerfallEncounterPool.Get();
		if (pool)
		{
			for (int i = 0; i < pool.monsters.Size(); i++)
			{
				let m = pool.monsters[i];
				if (m.cls != a.GetClass()) continue;
				if (!m.civilWarSafe) { w.unsafe++; DDLog.Debug(String.Format("DDWAR unsafe %s (%s) in a Civil War", a.GetClassName(), m.unsafeWhy)); }
				break;
			}
		}
	}

	static int Alive(int tid)
	{
		int n = 0;
		let it = level.CreateActorIterator(tid);
		Actor m;
		while (m = it.Next()) if (m.health > 0 && m.bIsMonster) n++;
		return n;
	}

	// Doom's A_Look never wakes a monster that has a hate TID by sound: it reads the monster's target instead of what it
	// heard (p_enemy.cpp). Unhelped, a Civil War army would sleep through gunfire next door. So an army member wakes on
	// hearing the player as any Doom monster does (A_Look's sound branch: an ambusher only if it can also see the player).
	static void Hear(int tid)
	{
		let it = level.CreateActorIterator(tid);
		Actor m;
		while (m = it.Next())
		{
			if (!m.bIsMonster || m.health <= 0 || !m.bHuntPlayers || m.target || !m.SeeState || !m.InStateSequence(m.CurState, m.SpawnState)) continue;
			Actor p = m.LastHeard;
			if (!p || !p.player || p.health <= 0 || !p.bShootable || (p.player.cheats & CF_NOTARGET) || m.IsFriend(p)) continue;
			if (m.bAmbush && !m.CheckSight(p, SF_SEEPASTBLOCKEVERYTHING)) continue;
			m.target = p;
			m.A_StartSound(m.SeeSound, CHAN_VOICE, CHANF_DEFAULT, 1, m.bBoss ? ATTN_NONE : ATTN_NORM);
			m.SetState(m.SeeState);
		}
	}

	override void Tick()
	{
		if (!ended && level.maptime % HEAR_TICS == 0) { Hear(TID_A); Hear(TID_B); }
		if (ended || --wait > 0) return;
		wait = CHECK_TICS;
		aliveA = Alive(TID_A);
		aliveB = Alive(TID_B);
		if (aliveA > 0 && aliveB > 0) return;
		ended = true;
		winner = aliveA > 0 ? 0 : aliveB > 0 ? 1 : -1;
		if (winner < 0) { DDLog.Debug(String.Format("DDWAR both armies are gone")); return; }
		let it = level.CreateActorIterator(TidOf(winner));
		Actor m;
		while (m = it.Next())
		{
			if (m.health <= 0 || !m.bIsMonster) continue;
			level.ExecuteSpecial(177, m, null, false, 0, 0, 3);
			turned++;
		}
		DDLog.Debug(String.Format("DDWAR army %s wiped out; %d survivors of army %s turn on the player", winner ? "A" : "B", turned, winner ? "B" : "A"));
	}
}
