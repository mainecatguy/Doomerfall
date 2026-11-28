// Test hook: with +set dd_localwar_test 1 on the door map from tools/encounter_placer/localwar_test.py, it spawns a
// local war room (10 Imps as half A, 10 Shotgun Guys as half B) behind a closed door, rigged through the real path
// (DoomerfallCivilWar.Rig with a war key), and 3 unrigged Zombiemen in the player's room as a control. The door is a
// line that blocks sight and movement but not sound, like a converted Daggerfall door's sight blocker. Timeline:
//   tic 5 spawn; tic 40 the player makes gunfire noise (A_AlertMonsters); tic 300 the door opens (the line's flags are
//   cleared); tic 1000 the summary. The player is in god mode and never fires. Prints "DDLWTEST" lines.
class DoomerfallLocalWarTest : StaticEventHandler
{
	const KEY = 4321;
	const SPAWN_TIC = 5;
	const NOISE_TIC = 40;
	const OPEN_TIC = 300;
	const END_TIC = 1000;

	bool active, spawned;
	Array<Actor> halfA, halfB;
	Array<Actor> control;
	int wokeBeforeOpen, wakeTic, crossDamage, sameDamage, damageToPlayer, killed[2], controlWokeTic;
	int badRig, badOpen;

	override void WorldLoaded(WorldEvent e)
	{
		let flag = CVar.FindCVar("dd_localwar_test");
		active = flag && flag.GetInt() == 1;
		spawnReport = flag && flag.GetInt() == 2;
		wakeTic = -1;
		controlWokeTic = -1;
	}

	// Mode 2, at tic 70 (the encounter test spawns at 45 and quits at 80): each local war room's members, by half.
	bool spawnReport;
	private void ReportSpawned()
	{
		let it = ThinkerIterator.Create("DoomerfallLocalWar", Thinker.STAT_USER);
		DoomerfallLocalWar w;
		int rooms = 0;
		while (w = DoomerfallLocalWar(it.Next()))
		{
			rooms++;
			int n[2], bad = 0;
			String cls = "";
			for (int h = 0; h < 2; h++)
			{
				let ai = level.CreateActorIterator(h ? w.tidB : w.tidA);
				Actor m;
				while (m = ai.Next())
				{
					if (m.health <= 0 || !m.bIsMonster) continue;
					n[h]++;
					if (!m.bAmbush || m.TIDtoHate != 0 || m.Species != (h ? 'DoomerfallArmyB' : 'DoomerfallArmyA') || !DoomerfallLocalWar.Asleep(m)) bad++;
					cls = cls .. (cls == "" ? "" : ",") .. (h ? "B:" : "A:") .. m.GetClassName();
				}
			}
			Console.Printf("DDLWSPAWN war %d tids %d/%d half-a %d half-b %d not-asleep-or-misrigged %d awake %d members %s", w.key, w.tidA, w.tidB, n[0], n[1], bad, w.awake, cls);
		}
		Console.Printf("DDLWSPAWN rooms %d", rooms);
	}

	private PlayerPawn Me() { return players[consoleplayer].mo; }

	private int HalfOf(Actor a)
	{
		if (halfA.Find(a) != halfA.Size()) return 0;
		return halfB.Find(a) != halfB.Size() ? 1 : -1;
	}

	private void Spawn()
	{
		spawned = true;
		Me().player.cheats |= CF_GODMODE;
		for (int h = 0; h < 2; h++)
		{
			class<Actor> cls = h ? "ShotgunGuy" : "DoomImp";
			for (int i = 0; i < 10; i++)
			{
				let a = Actor.Spawn(cls, ((h ? 120 : -440) + (i % 5) * 64, 300 + (i / 5) * 80, 0), NO_REPLACE);
				if (!a) continue;
				a.angle = 270;
				DoomerfallCivilWar.Rig(a, h, 3 | (KEY << 4));
				if (h) halfB.Push(a); else halfA.Push(a);
			}
		}
		for (int i = 0; i < 3; i++)
		{
			let z = Actor.Spawn("ZombieMan", (700 + i * 64, -900, 0), NO_REPLACE);
			if (z) { z.angle = 0; control.Push(z); }
		}
		Report("spawn");
	}

	// Rig state: before the door every member is deaf with no hate; after the room wakes each hates the other half.
	private void Report(String when)
	{
		let w = FindWar();
		for (int h = 0; h < 2; h++)
		{
			int alive = 0, bad = 0;
			int n = h ? halfB.Size() : halfA.Size();
			for (int i = 0; i < n; i++)
			{
				let m = h ? halfB[i] : halfA[i];
				if (!m || m.health <= 0) continue;
				alive++;
				int want = !w ? -1 : w.ended ? 0 : h ? w.tidA : w.tidB;
				bool ok = w && m.tid == (h ? w.tidB : w.tidA) && m.Species == (h ? 'DoomerfallArmyB' : 'DoomerfallArmyA');
				if (when == "spawn") ok = ok && m.bAmbush && m.TIDtoHate == 0;
				else ok = ok && m.TIDtoHate == want;
				if (!ok) bad++;
			}
			if (when == "spawn") badRig += bad; else badOpen += bad;
			Console.Printf("DDLWTEST state %s half %s alive %d bad %d tids %d/%d awake %d ended %d", when, h ? "B" : "A", alive, bad,
				w ? w.tidA : -1, w ? w.tidB : -1, w && w.awake, w && w.ended);
		}
	}

	private DoomerfallLocalWar FindWar()
	{
		let it = ThinkerIterator.Create("DoomerfallLocalWar", Thinker.STAT_USER);
		DoomerfallLocalWar w;
		while (w = DoomerfallLocalWar(it.Next())) if (w.key == KEY) return w;
		return null;
	}

	override void WorldThingDamaged(WorldEvent e)
	{
		if (!active || !e.DamageSource) return;
		int from = HalfOf(e.DamageSource);
		if (from < 0) return;
		if (e.Thing == Me()) { damageToPlayer += e.Damage; return; }
		int to = HalfOf(e.Thing);
		if (to == from) sameDamage += e.Damage;
		else if (to >= 0) crossDamage += e.Damage;
	}

	override void WorldThingDied(WorldEvent e)
	{
		if (!active) return;
		int h = HalfOf(e.Thing);
		if (h >= 0) killed[h]++;
	}

	override void WorldTick()
	{
		if (spawnReport && level.maptime == 70) ReportSpawned();
		if (!active) return;
		int t = level.maptime;
		if (!spawned && t >= SPAWN_TIC) Spawn();
		if (!spawned) return;
		if (t == NOISE_TIC) { Me().A_AlertMonsters(); Console.Printf("DDLWTEST tic %d gunfire noise", t); }
		if (controlWokeTic < 0)
			for (int i = 0; i < control.Size(); i++) if (control[i] && !DoomerfallLocalWar.Asleep(control[i])) { controlWokeTic = t; break; }
		let w = FindWar();
		if (t < OPEN_TIC)
		{
			for (int i = 0; i < halfA.Size(); i++) if (halfA[i] && !DoomerfallLocalWar.Asleep(halfA[i])) wokeBeforeOpen++;
			for (int i = 0; i < halfB.Size(); i++) if (halfB[i] && !DoomerfallLocalWar.Asleep(halfB[i])) wokeBeforeOpen++;
		}
		if (t == OPEN_TIC)
		{
			Console.Printf("DDLWTEST tic %d before the door: woke %d, cross damage %d, awake %d", t, wokeBeforeOpen, crossDamage, w && w.awake);
			for (int i = 0; i < level.Lines.Size(); i++)
			{
				let l = level.Lines[i];
				if (l.flags & Line.ML_BLOCKSIGHT) l.flags &= ~(Line.ML_BLOCKSIGHT | Line.ML_BLOCKING);
			}
			Me().SetOrigin((0, 40, 0), false);   // the player opens it standing in the doorway
			Me().angle = 90;
			Console.Printf("DDLWTEST tic %d door opened, the player in the doorway", t);
		}
		if (wakeTic < 0 && w && w.awake) { wakeTic = t; Console.Printf("DDLWTEST tic %d the room woke", t); }
		if (t == OPEN_TIC + 140) Report("open");
		if (t == END_TIC)
		{
			Report("end");
			Console.Printf("DDLWTEST summary woke-before-door %d wake-tic %d cross-damage %d same-damage %d damage-to-player %d killed-a %d killed-b %d "
				.. "control-woke-tic %d bad-rig %d bad-open %d", wokeBeforeOpen, wakeTic, crossDamage, sameDamage, damageToPlayer, killed[0], killed[1],
				controlWokeTic, badRig, badOpen);
			Console.Printf("DDLWTEST done");
		}
	}
}
