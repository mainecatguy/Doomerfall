// Local war surprise rooms (owner, 2026-11-27: "set them up like a civil war room but make sure they're asleep until
// the player opens the door"). A united dungeon's local war room holds two halves, the dungeon's own army and a squad
// of another army, all Civil War safe (EncounterBudget.zs). Each room is a small Civil War of its own: its own pair of
// TIDs and the two army species, like a Civil War dungeon's armies (CivilWar.zs). The hate is held back until the
// room wakes, using Doom's own sleeping behaviour: the halves spawn deaf (the ambush flag, so gunfire elsewhere does
// not wake them) with no Thing_Hate, and idle like any sleeping Doom monster. When one of them notices the player
// (seeing them when the door opens, or being hurt), every member gets Thing_Hate toward the other half with the
// room's stance, and the halves fight. When one half is gone, the survivors' hate is cleared (Thing_Hate(0, 0, 3))
// and they turn on the player, as in a Civil War. TIDs, species, flags and this thinker are saved with the level.
//
// dd_monsters.cpp calls DoomerfallCivilWar.Rig for each local war mook, which passes it here.

class DoomerfallLocalWar : Thinker
{
	const FIRST_TID = 31743;   // above the Civil War pair (CivilWar.zs)
	const CHECK_TICS = 8;

	int key, stance, tidA, tidB, wait;
	bool awake, ended;
	int riggedA, riggedB;

	static DoomerfallLocalWar Get(int key, int stance)
	{
		let it = ThinkerIterator.Create("DoomerfallLocalWar", STAT_USER);
		DoomerfallLocalWar w;
		int next = FIRST_TID;
		while (w = DoomerfallLocalWar(it.Next()))
		{
			if (w.key == key) return w;
			next = max(next, w.tidB + 1);
		}
		w = new("DoomerfallLocalWar");
		w.ChangeStatNum(STAT_USER);
		w.key = key;
		w.stance = stance;
		w.tidA = level.FindUniqueTid(next);
		w.tidB = level.FindUniqueTid(w.tidA + 1);
		w.wait = CHECK_TICS;
		return w;
	}

	// Joins `a` to half `half` (0 the dungeon's army, 1 the other army) of the room with war key `key`.
	static void Rig(Actor a, int half, int stance, int key)
	{
		if (stance != 1 && stance != 3 && stance != 5) stance = 3;
		let w = Get(key, stance);
		a.ChangeTid(half ? w.tidB : w.tidA);
		a.A_SetSpecies(half ? 'DoomerfallArmyB' : 'DoomerfallArmyA');
		if (half) w.riggedB++; else w.riggedA++;
		if (w.awake) w.Hate(a, half);   // a late arrival (a spawner's monster claimed after the room woke)
		else a.bAmbush = true;
		let pool = DoomerfallEncounterPool.Get();
		if (!pool) return;
		for (int i = 0; i < pool.monsters.Size(); i++)
		{
			let m = pool.monsters[i];
			if (m.cls != a.GetClass()) continue;
			if (!m.civilWarSafe) DDLog.Debug(String.Format("DDWAR unsafe %s (%s) in a local war", a.GetClassName(), m.unsafeWhy));
			break;
		}
	}

	void Hate(Actor a, int half)
	{
		if (ended) level.ExecuteSpecial(177, a, null, false, 0, 0, 3);
		else level.ExecuteSpecial(177, a, null, false, 0, half ? tidA : tidB, stance);
	}

	// Some living member has left its Spawn state: it saw the player, or something hurt it. (Not "has a target": A_Look
	// sets the target to a heard player even when the ambush flag keeps the monster asleep.)
	static bool Asleep(Actor m) { return m.InStateSequence(m.CurState, m.SpawnState); }

	bool Noticed(int tid)
	{
		let it = level.CreateActorIterator(tid);
		Actor m;
		while (m = it.Next()) if (m.health > 0 && m.bIsMonster && !Asleep(m)) return true;
		return false;
	}

	int HateAll(int half)
	{
		int n = 0;
		let it = level.CreateActorIterator(half ? tidB : tidA);
		Actor m;
		while (m = it.Next())
		{
			if (m.health <= 0 || !m.bIsMonster) continue;
			Hate(m, half);
			n++;
		}
		return n;
	}

	override void Tick()
	{
		if (ended || --wait > 0) return;
		wait = CHECK_TICS;
		if (!awake)
		{
			if (!Noticed(tidA) && !Noticed(tidB)) return;
			awake = true;
			int a = HateAll(0), b = HateAll(1);
			DDLog.Debug(String.Format("DDWAR local war %d wakes: half A %d (tid %d), half B %d (tid %d)", key, a, tidA, b, tidB));
			return;
		}
		int aliveA = DoomerfallCivilWar.Alive(tidA), aliveB = DoomerfallCivilWar.Alive(tidB);
		if (aliveA > 0 && aliveB > 0) return;
		ended = true;
		int winner = aliveA > 0 ? 0 : aliveB > 0 ? 1 : -1;
		int turned = winner < 0 ? 0 : HateAll(winner);
		DDLog.Debug(String.Format("DDWAR local war %d over: %d survivors of half %s turn on the player", key, turned, winner < 0 ? "-" : winner ? "B" : "A"));
	}
}
