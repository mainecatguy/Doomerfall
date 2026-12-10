version "4.14"

// Quest foe persistence route (quest_foes.py run NAME --quest QUEST [--load SAVE]). Static, so it keeps its phase across
// map changes. Fresh: once inside the building, kills one follower (dd_mon_test_kill 1) and then quest leaders
// (dd_mon_test_kill 2, -ddmontest), leaves through the building's exit door (the map change autosaves), turns round and
// goes back in through the same town door, and reports the living monsters on leaving and on coming back.
// Load: after a save loads, does the same trip without killing (from outside it only goes in).
// Dungeon: a fresh session in Privateer's Hold's town; goes in through the dungeon's door, then as Stay.
// Stay (a dungeon, whose exit this route does not know): kills as Fresh does, then only counts.
// House (--house DOOR): a fresh session in Privateer's Hold's town; goes in through that town building's door, then as
// Fresh, but leaves by Use from where it arrived inside, facing back (the exit door is just behind the arrival spot).
// Load in a house (--load with --house): the same, from where the save put the player.
// In a house the tester first steps to where an open spot (QFProbe: radius 40, 64 high, level with it) is 45 units
// (1.5 m) ahead, so the test's marker lands on open floor as a real quest marker does, not against a wall.
// In a house the tester is not solid until the kills start (the test's quest marker is 1.5 m in front of it, and the
// placer would count its body as in the way), and it can be targeted, so QFFIGHT shows whether each monster attacks.
class QFProbe : Actor
{
	Default { Radius 40; Height 64; +SOLID; +NOGRAVITY; +NOBLOCKMAP; +DONTSPLASH; }
}

class QFRoute : StaticEventHandler
{
	static const double EXITSPOT[] = { @EXIT@ };
	static const double DOOR[] = { @DOOR@ };	// Dungeon mode: the town door into Privateer's Hold
	const KILLFROM = 35 * 25;
	const EVERY = 35 * 7;
	const KILLCOUNT = @KILLS@;
	const LIMIT = 35 * 30;
	int phase, timer, kills, atLeave;
	vector3 arrival;
	double arrivalAngle;
	bool load, stay, dungeon, house, entered, done;
	vector3 inArrival;
	double inAngle;
	Array<Actor> shooters;
	Array<int> shots;
	Array<Actor> attackers;
	Array<Actor> hitters;
	Array<int> dealt;
	int puffs;

	override void OnRegister() { load = "@MODE@" ~== "load"; dungeon = "@MODE@" ~== "dungeon"; house = @HOUSE@; stay = dungeon || "@MODE@" ~== "stay"; }

	static int Living()
	{
		int n = 0;
		let it = ThinkerIterator.Create("Actor");
		Actor mo;
		while (mo = Actor(it.Next()))
			if (mo.bISMONSTER && mo.health > 0 && !mo.player) n++;
		return n;
	}

	static int Corpses()
	{
		int n = 0;
		let it = ThinkerIterator.Create("Actor");
		Actor mo;
		while (mo = Actor(it.Next()))
			if (mo.bISMONSTER && mo.health <= 0 && !mo.player) n++;
		return n;
	}

	// --gone: every corpse is destroyed after the kills, so only a tombstone can keep those monsters away.
	static int DestroyCorpses()
	{
		Array<Actor> corpses;
		let it = ThinkerIterator.Create("Actor");
		Actor mo;
		while (mo = Actor(it.Next())) if (mo.bISMONSTER && mo.health <= 0 && !mo.player) corpses.Push(mo);
		for (int i = 0; i < corpses.Size(); i++) corpses[i].Destroy();
		return corpses.Size();
	}

	// One point of damage to every monster near the player, where the quest marker is, so a quest leader is 'injured'.
	static void Hurt(PlayerPawn p)
	{
		let it = ThinkerIterator.Create("Actor");
		Actor mo;
		while (mo = Actor(it.Next()))
			if (mo.bISMONSTER && mo.health > 1 && p.Distance3D(mo) < 400) mo.DamageMobj(p, p, 1, 'None', DMG_FORCED | DMG_NO_PAIN);
		Console.Printf("QF hurt the monsters nearby");
	}

	override void WorldThingSpawned(WorldEvent e)
	{
		let t = e.thing;
		String cn = "";
		if (t) cn = t.GetClassName();
		if (house && !t.bMISSILE && !t.bISMONSTER && cn.IndexOf("Puff") >= 0) puffs++;	// hitscan shots spawn no missile
		if (!house || !t || !t.bMISSILE || !t.target || !t.target.bISMONSTER) return;
		int i = shooters.Find(t.target);
		if (i == shooters.Size()) { shooters.Push(t.target); shots.Push(0); }
		shots[i]++;
	}

	// The nearest spot (within 320 units, in sight of the tester) where a QFProbe fits level with the floor, with a spot
	// 45 units short of it, on the same line from the tester, where the tester fits; the tester moves there, facing it.
	void StepToOpenFloor(PlayerPawn p)
	{
		let probe = Actor.Spawn("QFProbe", p.pos);
		int level_ = 0, low = 0, blocked = 0, unseen = 0;
		for (int d = 0; d <= 320 && probe; d += 16)
			for (int a = 0; a < 360; a += 15)
			{
				vector2 dir = (cos(a), sin(a));
				probe.SetOrigin((p.pos.xy + dir * d, p.floorz), false);
				double fz = probe.GetZAt(), cz = probe.GetZAt(flags: GZF_CEILING);
				if (abs(fz - p.floorz) > 8) { level_++; continue; }
				if (cz - fz < 64) { low++; continue; }
				probe.SetOrigin((probe.pos.xy, fz), false);
				if (!probe.TestMobjLocation()) { blocked++; continue; }
				if (!p.CheckSight(probe, SF_IGNOREVISIBILITY)) { unseen++; continue; }
				vector3 back = p.pos, at = (p.pos.xy + dir * (d - 45), p.floorz);
				p.SetOrigin(at, false);
				if (p.TestMobjLocation())
				{
					p.angle = a;
					p.vel = (0, 0, 0);
					Console.Printf("QFSTEP open spot %.0f,%.0f, tester at %.0f,%.0f angle %d", probe.pos.x, probe.pos.y, at.x, at.y, a);
					probe.Destroy();
					return;
				}
				p.SetOrigin(back, false);
			}
		if (probe) probe.Destroy();
		Console.Printf("QFSTEP no open spot (tester floor %.1f ceiling %.1f at %.0f,%.0f; not level %d, low %d, blocked %d, unseen %d)", p.floorz, p.ceilingz, p.pos.x, p.pos.y, level_, low, blocked, unseen);
	}

	// Monsters seen in their missile or melee attack states, or in a bright (muzzle-flash) frame: DRLA attack states
	// jump to their own labels, outside MissileState's sequence.
	void WatchAttacks()
	{
		let it = ThinkerIterator.Create("Actor");
		Actor mo;
		while (mo = Actor(it.Next()))
			if (mo.bISMONSTER && mo.health > 0 && !mo.player && attackers.Find(mo) == attackers.Size()
				&& (mo.InStateSequence(mo.CurState, mo.MissileState) || mo.InStateSequence(mo.CurState, mo.MeleeState) || mo.CurState.bFullbright))
				attackers.Push(mo);
	}

	override void WorldThingDamaged(WorldEvent e)
	{
		let src = e.DamageSource;
		if (!house || !src || !src.bISMONSTER || src.player) return;
		int i = hitters.Find(src);
		if (i == hitters.Size()) { hitters.Push(src); dealt.Push(0); }
		dealt[i] += e.Damage;
	}

	void Fight()
	{
		let it = ThinkerIterator.Create("Actor");
		Actor mo;
		while (mo = Actor(it.Next()))
			if (mo.bISMONSTER && mo.health > 0 && !mo.player)
			{
				int i = shooters.Find(mo);
				Console.Printf("QFFIGHT %s radius %.0f height %.0f at %.1f,%.1f health %d target %s shots %d attacked %s damage dealt %d (bullet puffs in the room so far %d)", mo.GetClassName(), mo.radius, mo.height, mo.pos.x, mo.pos.y, mo.health,
					mo.target ? mo.target.GetClassName() : 'None', i < shooters.Size() ? shots[i] : 0, attackers.Find(mo) < attackers.Size() ? "yes" : "no", hitters.Find(mo) < hitters.Size() ? dealt[hitters.Find(mo)] : 0, puffs);
			}
	}

	void Finish(String why) { Console.Printf("QFDONE %s", why); done = true; }

	void Press(PlayerPawn p, vector3 at, double angle)
	{
		p.SetOrigin(at, false);
		p.vel = (0, 0, 0);
		p.angle = angle;
		p.pitch = 0;
		CVar.FindCVar("dd_tm_use").SetInt(1);
	}

	override void WorldTick()
	{
		if (done || !playeringame[0] || !players[0].mo) return;
		let p = players[0].mo;
		p.bNOTARGET = !house || @NOTARGET@;	// --notarget in a house: the pack stays idle (followers Doom never stores as changed)
		players[0].cheats |= CF_GODMODE;
		bool inside = level.MapName.Left(3) ~== "DDS" || level.MapName ~== "MAP01";	// MAP01: Privateer's Hold
		bool town = level.MapName.Left(3) ~== "DDT";
		if (house) p.bSOLID = phase != 0 || !inside;
		if (house && inside && phase <= 1) WatchAttacks();
		timer++;
		if (level.maptime % 350 == 1) Console.Printf("QF status phase %d timer %d map %s living %d", phase, timer, level.MapName, Living());
		switch (phase)
		{
		case 0: // Wait for the quest to start and its packs to spawn.
			if ((dungeon || house && !load) && !inside)
			{
				if (level.maptime > 8 && CVar.FindCVar("dd_sync_df_phase").GetInt() == 3 && timer % (35 * 3) == 0)
					Press(p, (DOOR[0] + DOOR[3] * 48, DOOR[1] + DOOR[4] * 48, DOOR[2]), atan2(-DOOR[4], -DOOR[3]));
				break;
			}
			if ((dungeon || house) && !entered) { entered = true; timer = 0; inArrival = p.pos; inAngle = p.angle; Console.Printf("QFINSIDE map %s", level.MapName); if (house && !load) StepToOpenFloor(p); }
			if (load && timer == 35 * 8)
			{
				Console.Printf("QFLOADED map %s living %d corpses %d", level.MapName, Living(), Corpses());
				phase = stay ? 1 : inside ? 2 : 3;
				timer = 0;
				break;
			}
			if (load || !inside || timer < KILLFROM) break;
			phase = 1;
			timer = 0;
			break;
		case 1: // One follower, then quest leaders.
			// Turn slowly: Daggerfall places a 'create foe' ambush 5 to 20 m away just outside its camera's view, which
			// in a small house only fits in some directions.
			p.angle += 2;
			if (timer == 35 * 3) Hurt(p);
			if (house && (timer == 35 * 6 || timer == 35 * 14)) Fight();	// 14 s: a second report, with --kills 0 the leader is still alive
			if (timer % EVERY != 1 || (KILLCOUNT == 0 && timer < 35 * 15)) break;	// No kills: time for the hurt and what the quest does after it.
			if (kills < KILLCOUNT)
			{
				bool follower = kills == 0 && !@LEADERFIRST@;	// --leaderfirst: the quest leader dies first, so its followers live on
				CVar.FindCVar("dd_mon_test_kill").SetInt(follower ? 1 : 2);
				Console.Printf("QF asked for %s kill %d, living %d", follower ? "follower" : "quest leader", kills, Living());
				kills++;
				break;
			}
			if (@GONE@) Console.Printf("QFGONE destroyed %d corpses", DestroyCorpses());
			phase = stay ? 5 : 2;
			timer = 0;
			break;
		case 5:
			if (timer == 35 * @STAY@) { Console.Printf("QFSTAY living %d", Living()); Finish("route"); }
			break;
		case 2: // Leave through the exit door.
			if (town) { arrival = p.pos; arrivalAngle = p.angle; Console.Printf("QFOUTSIDE map %s", level.MapName); phase = 3; timer = 0; break; }
			if (timer == 1) { atLeave = Living(); Console.Printf("QFLEAVE living %d corpses %d", atLeave, Corpses()); }
			if (timer > LIMIT) { Console.Printf("QFFAIL could not leave"); Finish("failed"); break; }
			if (timer % (35 * 3) == 2 && house) Press(p, inArrival, inAngle + 180);
			else if (timer % (35 * 3) == 2) Press(p, (EXITSPOT[0] + EXITSPOT[3] * 40, EXITSPOT[1] + EXITSPOT[4] * 40, EXITSPOT[2]), atan2(-EXITSPOT[4], -EXITSPOT[3]));
			break;
		case 3: // Outside: turn round and go back in through the door just left.
			if (timer == 1 && load) { arrival = p.pos; arrivalAngle = p.angle; }
			if (inside) { Console.Printf("QFBACK map %s", level.MapName); phase = 4; timer = 0; break; }
			if (timer > 35 * 4 + LIMIT) { Console.Printf("QFFAIL could not go back in"); Finish("failed"); break; }
			if (timer >= 35 * 4 && timer % (35 * 3) == 0) Press(p, arrival, arrivalAngle + 180);
			break;
		case 4: // Back inside: let the list arrive, then count.
			if (timer == 35 * 8) Console.Printf("QFCOUNT living %d corpses %d", Living(), Corpses());
			if (timer < 35 * 25) break;	// Time for a turn-in after a load (-dfquestturnin).
			Console.Printf("QFREENTRY living %d, at leave %d, corpses %d", Living(), atLeave, Corpses());
			Finish("route");
			break;
		}
	}
}
