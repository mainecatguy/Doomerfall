version "4.14"

// Civil War armies are normal enemies (owner, 2026-12-10), in a real paired New Game arrival in Privateer's Hold
// (which rolls a Civil War). The player is in god mode but can be targeted, and never fires. Logged from the tic the
// war's thinker appears (war time):
//   CNTARGET  the first time a war monster targets the player: army, class, distance, whether it can see the player
//             (IsVisible, as A_Look checks), whether it last heard the player, whether the player had hurt it (never).
//   at war time 5 s the player makes a noise where they stand (SoundAlert, as a gunshot does);
//   at war time 10 s and 15 s, for an army none of whose monsters has targeted the player yet, the player is moved
//             near one of its idle monsters (a free spot 160 units in front of it) and makes a noise;
//   at war time 25 s the summary: per army, monsters, deaths, damage dealt to the other army, monsters that targeted
//             the player, and of those, any the player had hurt first.
// Test only, loaded by tools/civilwar_normal/normal.py. Every line starts with CN; normal.py renames them PDCN.
class CNHarness : EventHandler
{
	const NOISE_AT = 35 * 5;
	const VISIT_A = 35 * 10;
	const VISIT_B = 35 * 15;
	const END_AT = 35 * 25;

	int warStart;
	bool done;
	int rigged[2], died[2], crossDamage[2], targeted[2], hurtFirst[2], sawFirst[2], heardFirst[2];
	Array<Actor> seen;        // monsters already logged as targeting the player
	Array<Actor> hurt;        // monsters the player hurt

	static int SideOf(Actor a) { return !a ? -1 : a.tid == 31741 ? 0 : a.tid == 31742 ? 1 : -1; }

	override void WorldThingDamaged(WorldEvent e)
	{
		if (done || warStart <= 0 || !e.Thing) return;
		int to = SideOf(e.Thing), from = SideOf(e.DamageSource);
		if (e.DamageSource && e.DamageSource.player && hurt.Find(e.Thing) == hurt.Size()) hurt.Push(e.Thing);
		if (from >= 0 && to >= 0 && from != to) crossDamage[from] += e.Damage;
	}

	override void WorldThingDied(WorldEvent e)
	{
		if (done || warStart <= 0) return;
		int s = SideOf(e.Thing);
		if (s >= 0) died[s]++;
	}

	void Noise(PlayerPawn p, String why)
	{
		p.SoundAlert(p);
		Console.Printf("CNNOISE %s at war %d, player at %.0f %.0f %.0f", why, level.maptime - warStart, p.pos.x, p.pos.y, p.pos.z);
	}

	// Moves the player to a free spot in front of an idle monster of army `side`, so it can see them; then a noise.
	void Visit(PlayerPawn p, int side)
	{
		if (targeted[side]) return;
		let it = level.CreateActorIterator(side ? 31742 : 31741);
		Actor m;
		vector3 old = p.pos;
		while (m = it.Next())
		{
			if (m.health <= 0 || m.target) continue;
			for (double d = 160; d >= 96; d -= 32)
			{
				vector2 spot = m.pos.xy + Actor.AngleToVector(m.angle, d);
				p.SetOrigin((spot.x, spot.y, m.floorz), false);
				p.angle = p.AngleTo(m);
				if (p.TestMobjLocation() && p.CheckSight(m))
				{
					Console.Printf("CNVISIT army %s: player moved %.0f units in front of %s", side ? "B" : "A", d, m.GetClassName());
					Noise(p, "visit");
					return;
				}
			}
		}
		p.SetOrigin(old, false);
		Console.Printf("CNVISIT army %s: no idle monster with a free spot in front", side ? "B" : "A");
	}

	override void WorldTick()
	{
		if (done || !playeringame[0] || !players[0].mo) return;
		let p = players[0].mo;
		players[0].cheats |= CF_GODMODE;
		if (warStart <= 0)
		{
			if (!(level.MapName ~== "MAP01") || CVar.FindCVar("dd_sync_df_phase").GetInt() != 3) return;
			if (!ThinkerIterator.Create("DoomerfallCivilWar", Thinker.STAT_USER).Next()) return;
			warStart = level.maptime;
			Console.Printf("CNWAR started at map time %d, player at %.0f %.0f %.0f", warStart, p.pos.x, p.pos.y, p.pos.z);
			return;
		}
		int t = level.maptime - warStart;
		for (int side = 0; side < 2; side++)
		{
			let it = level.CreateActorIterator(side ? 31742 : 31741);
			Actor m;
			while (m = it.Next())
			{
				if (m.health <= 0 || m.target != p || seen.Find(m) != seen.Size()) continue;
				seen.Push(m);
				targeted[side]++;
				bool sees = m.IsVisible(p, m.bLookAllAround), heard = m.LastHeard == p, wasHurt = hurt.Find(m) != hurt.Size();
				if (sees) sawFirst[side]++; else if (heard) heardFirst[side]++;
				if (wasHurt) hurtFirst[side]++;
				Console.Printf("CNTARGET war %d army %s %s dist %.0f sees %d heard %d hurt-by-player-first %d", t, side ? "B" : "A",
					m.GetClassName(), m.Distance3D(p), sees, heard, wasHurt);
			}
		}
		if (t == 1) for (int side = 0; side < 2; side++) rigged[side] = DoomerfallCivilWar.Alive(side ? 31742 : 31741);
		if (t == NOISE_AT) Noise(p, "start");
		if (t == VISIT_A) Visit(p, 0);
		if (t == VISIT_B) Visit(p, 1);
		if (t == END_AT)
		{
			for (int side = 0; side < 2; side++)
				Console.Printf("CNARMY %s monsters %d died %d damage-to-other-army %d targeted-player %d saw %d heard %d hurt-by-player-first %d",
					side ? "B" : "A", rigged[side], died[side], crossDamage[side], targeted[side], sawFirst[side], heardFirst[side], hurtFirst[side]);
			Console.Printf("CNDONE passed");
			done = true;
		}
	}
}
