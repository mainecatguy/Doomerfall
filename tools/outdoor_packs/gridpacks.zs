version "4.14"

// Grid pack test harness (gridpacks.py). Daggerfall's -dfgridpacktest puts one pack 400 units east of the player and
// moves the clock. The player is notarget. A is the first tic a living monster stands within RANGE after a map or save
// was loaded. Logs "GP state WHEN" with one "GP member WHEN class living|dead health" line per monster, and acts:
//   wild: A+3 s untouched + autosave; A+10 hurt one, kill one; A+14 marked; A+55 after18 + autosave; A+62 kill the
//         rest; A+66 cleared + autosave.
//   load: A+3 loaded; A+55 after6; A+60 kill the rest; A+64 cleared + autosave.
//   town: A+3 untouched; A+10 hurt one, kill one; A+14 marked; A+55 day; A+90 the player hides (a kept member does not
//         come back in view); A+100 the player goes back to them; A+102 night2.
//   walk: A+3 untouched; walk away and back; A+30 back (the same living pack must be here).
//   dead: 40 s after the save is up: loaded.
//   herd: A+3 untouched; A+6 hurt one; A+8 the player moves out of every member's sight, 2500+ units away; Daggerfall
//         moves the pack's spot 2000 units north (1500 Doom units) at about A+24; A+45 away; A+46 the player comes
//         back next to them; A+48 rejoined. Since run 20261205-214638 the pack rejoins only after leaving Doom's window,
//         and hiding keeps it in the window, so the members must still be where they were (Doom's AI owns them).
//   fight: a real fight (the player is in god mode, not notarget, and hurts one member as the source, so the pack
//         targets the player) while Daggerfall moves the spot north at about A+24: A+40 fighting (no rejoin while they
//         fight in sight); A+42 the player hides south; A+75 after (where they went: chasing, or rejoined north).
//   lose: a pack that fought the player loses them: god mode; A+6 the player (as the source) hurts one member and kills
//         another, so the pack targets the player; A+8 the player runs 16,200 units east (out of Doom's window: the fought
//         members are kept as rows) and from then on is notarget (the pack has lost them: rebuilt members do not take the
//         player again); Daggerfall moves the spot north at about A+24; A+40 the player runs back; A+46 back (since
//         run 20261205-214638 the kept member is already back at the new spot: hurt still hurt, about 1500 units north
//         of before; the dead one still dead); A+47 the player hides south; A+65 the player goes to them; A+67 rejoined.
//   real: the real grid, no test pack: every 15 s a report of all monsters within 40000 units.
//   many: 24 slaughter-sized packs (-dfarealevel 30) whose herds wander: A+10 report of all monsters; A+12 the player
//         hides (out of their sight and range, in Doom's window); A+15 to A+55 frame times.
class GPHarness : StaticEventHandler
{
	int timer, arrived;
	const RANGE = 2500;
	int reach;
	Vector3 home;

	override void OnRegister() { arrived = -1; reach = RANGE; }
	override void WorldLoaded(WorldEvent e) { if (e.IsSaveGame) { timer = 0; arrived = -1; } }	// not on a stitched map change

	static bool Monster(Actor mo) { return mo && mo.bISMONSTER && !mo.bFRIENDLY && !mo.player; }

	void Report(Actor p, String when)
	{
		int living = 0, dead = 0;
		Actor mo;
		let it = ThinkerIterator.Create("Actor");
		while (mo = Actor(it.Next()))
		{
			if (!Monster(mo) || p.Distance2D(mo) > reach) continue;
			if (mo.health > 0) living++;
			else dead++;
			Console.Printf("GP member %s %s %s %d at %.0f,%.0f%s", when, mo.GetClassName(), mo.health > 0 ? "living" : "dead", max(mo.health, 0), mo.pos.x, mo.pos.y, mo.target ? " (has a target)" : "");
		}
		Console.Printf("GP state %s: %d living, %d dead", when, living, dead);
	}

	void Act(Actor p, bool all)
	{
		int n = 0;
		Actor mo;
		let it = ThinkerIterator.Create("Actor");
		while (mo = Actor(it.Next()))
		{
			if (!Monster(mo) || mo.health <= 0 || p.Distance2D(mo) > RANGE) continue;
			if (!all && n == 0) mo.DamageMobj(null, null, max(1, mo.health / 2), 'None', DMG_FORCED | DMG_NO_PAIN);
			else if (all || n == 1) mo.DamageMobj(null, null, mo.health + 1000, 'None', DMG_FORCED);
			n++;
		}
		Console.Printf("GP acted on %d (%s)", n, all ? "killed all" : "hurt one, killed one");
	}

	void Hurt(Actor p)
	{
		Actor mo;
		let it = ThinkerIterator.Create("Actor");
		while (mo = Actor(it.Next()))
			if (Monster(mo) && mo.health > 0 && p.Distance2D(mo) <= RANGE) { mo.DamageMobj(null, null, max(1, mo.health / 2), 'None', DMG_FORCED | DMG_NO_PAIN); Console.Printf("GP hurt one"); return; }
	}

	// The player hurts one member a little: the pack wakes up and targets the player.
	void Provoke(Actor p)
	{
		Actor mo;
		let it = ThinkerIterator.Create("Actor");
		while (mo = Actor(it.Next()))
			if (Monster(mo) && mo.health > 0 && p.Distance2D(mo) <= RANGE) { mo.DamageMobj(p, p, max(1, mo.health / 4), 'None', DMG_FORCED); Console.Printf("GP provoked one"); return; }
	}

	// The player hurts the first member by half and kills the second, as the source: the pack targets the player.
	void Strike(Actor p)
	{
		int n = 0;
		Actor mo;
		let it = ThinkerIterator.Create("Actor");
		while (mo = Actor(it.Next()))
		{
			if (!Monster(mo) || mo.health <= 0 || p.Distance2D(mo) > RANGE) continue;
			mo.DamageMobj(p, p, n == 0 ? max(1, mo.health / 2) : mo.health + 1000, 'None', DMG_FORCED | (n == 0 ? DMG_NO_PAIN : 0));
			n++;
		}
		Console.Printf("GP struck %d", n);
	}

	// Whether the player sees a spot: a probe stands there for the check.
	bool SeesSpot(Actor p, Vector2 at)
	{
		let probe = Actor.Spawn("DoomImp", (at.x, at.y, p.GetZAt(at.x, at.y, 0, GZF_ABSOLUTEPOS)));
		if (!probe) return false;
		bool seen = p.CheckSight(probe, SF_IGNOREVISIBILITY);
		probe.ClearCounters();
		probe.Destroy();
		return seen;
	}

	bool SeenByAny(Actor p)
	{
		Actor mo;
		let it = ThinkerIterator.Create("Actor");
		while (mo = Actor(it.Next()))
			if (Monster(mo) && mo.health > 0 && (p.Distance2D(mo) < 2500 || p.CheckSight(mo, SF_IGNOREVISIBILITY))) return true;
		return false;
	}

	// The first spot 2500-9000 units from home, south first (the herd moves north), where no living monster is near or in
	// sight, at least 3500 units from the herd's next spot (home + 1500 north), and out of sight of home and of that spot
	// (where Doom brings the pack's kept members back).
	void Hide(Actor p)
	{
		for (double d = 2500; d <= 9000; d += 500)
			for (int n = 0; n < 16; n++)
			{
				double a = 270 + ((n + 1) / 2) * 22.5 * (n % 2 ? 1 : -1);
				double x = home.x + d * cos(a), y = home.y + d * sin(a);
				p.SetOrigin((x, y, p.GetZAt(x, y, 0, GZF_ABSOLUTEPOS)), false);
				p.vel = (0, 0, 0);
				if (!SeenByAny(p) && (x - home.x) ** 2 + (y - home.y - 1500) ** 2 >= 3500 ** 2 && !SeesSpot(p, home.xy) && !SeesSpot(p, home.xy + (0, 1500))) { Console.Printf("GP hidden at %.0f,%.0f", x, y); return; }
			}
		Console.Printf("GP found no hiding spot");
	}

	// Next to the first living monster within 9000 units.
	void GoBack(Actor p)
	{
		Actor mo;
		let it = ThinkerIterator.Create("Actor");
		while (mo = Actor(it.Next()))
			if (Monster(mo) && mo.health > 0 && p.Distance2D(mo) <= 9000)
			{
				double x = mo.pos.x - 400;
				p.SetOrigin((x, mo.pos.y, p.GetZAt(x, mo.pos.y, 0, GZF_ABSOLUTEPOS)), false);
				Console.Printf("GP back next to %s at %.0f,%.0f", mo.GetClassName(), mo.pos.x, mo.pos.y);
				return;
			}
		Console.Printf("GP no living monster to go back to");
	}

	bool measuring, measured;
	ui double lastMs, worstMs, sumMs;
	ui int frames, over20, over10;
	ui bool printed;

	override void RenderOverlay(RenderEvent e)
	{
		if (!measuring) { lastMs = 0; return; }
		double now = MSTimeF();
		if (lastMs > 0)
		{
			double d = now - lastMs;
			frames++;
			sumMs += d;
			worstMs = max(worstMs, d);
			if (d > 20) over20++;
			if (d > 10) over10++;
		}
		lastMs = now;
	}

	override void UiTick()
	{
		if (measured && !printed && frames > 0) { printed = true; Console.Printf("GP frames %d, mean %.2f ms, worst %.1f ms, over 20 ms %d, over 10 ms %d", frames, sumMs / frames, worstMs, over20, over10); }
	}

	bool AtSec(int seconds) { return arrived >= 0 && timer == arrived + 35 * seconds; }

	override void WorldTick()
	{
		Actor p = players[0].mo;
		if (!p) return;
		String mode = "@MODE@";
		if (mode == "fight" || mode == "lose") players[0].cheats |= CF_GODMODE;
		if ((mode != "fight" && mode != "lose") || (mode == "lose" && arrived >= 0 && timer - arrived >= 35 * 8)) players[0].cheats |= CF_NOTARGET;
		timer++;
		if (mode == "real" || mode == "realtown")
		{
			reach = 40000;
			if (timer % (35 * 15) == 0) Report(p, String.Format("t%d", timer / 35));
			if (timer == 35 * (mode == "real" ? 125 : 300)) Console.Printf("GPDONE");
			return;
		}
		if (mode == "dead")
		{
			if (timer == 35 * 40) { Report(p, "loaded"); Console.Printf("GPDONE"); }
			return;
		}
		if (arrived < 0 && timer > 35 * 3)
		{
			Actor mo;
			let it = ThinkerIterator.Create("Actor");
			while (mo = Actor(it.Next()))
				if (Monster(mo) && mo.health > 0 && p.Distance2D(mo) <= RANGE) { arrived = timer; Console.Printf("GP pack here"); break; }
		}
		if (mode == "many")	// 24 slaughter-sized packs: A+10 report; frame times from A+15 for 40 s (RenderOverlay)
		{
			if (AtSec(3)) home = p.pos;
			if (AtSec(10)) { reach = 40000; Report(p, "shown"); reach = RANGE; }
			if (AtSec(12)) Hide(p);	// out of every pack's sight and range, still in Doom's window
			if (AtSec(15)) measuring = true;
			if (AtSec(55)) { measuring = false; measured = true; }
			if (AtSec(58)) Console.Printf("GPDONE");
			return;
		}
		if (mode == "walk")	// walk 16,200 units east (about 2.6 chunks: the pack's chunk leaves Doom's window, its spot stays listed) and back
		{
			if (AtSec(3)) Report(p, "untouched");
			int t = arrived >= 0 ? timer - arrived - 35 * 5 : -1;
			if (t >= 0 && t < 270)
			{
				double nx = p.pos.x + (t < 135 ? 120 : -120);
				p.SetOrigin((nx, p.pos.y, p.GetZAt(nx, p.pos.y, 0, GZF_ABSOLUTEPOS)), false);
				p.vel = (0, 0, 0);
			}
			if (t == 135) Report(p, "away");
			if (AtSec(30)) Report(p, "back");
			if (AtSec(33)) Console.Printf("GPDONE");
			return;
		}
		if (mode == "lose")
		{
			if (AtSec(3)) { Report(p, "untouched"); home = p.pos; }
			if (AtSec(6)) Strike(p);
			if (AtSec(7)) Report(p, "fought");
			int away = arrived >= 0 ? timer - arrived - 35 * 8 : -1, back = arrived >= 0 ? timer - arrived - 35 * 40 : -1;
			if ((away >= 0 && away < 135) || (back >= 0 && back < 135))
			{
				double nx = p.pos.x + (back >= 0 ? -120 : 120);
				p.SetOrigin((nx, p.pos.y, p.GetZAt(nx, p.pos.y, 0, GZF_ABSOLUTEPOS)), false);
				p.vel = (0, 0, 0);
			}
			if (AtSec(20)) Report(p, "away");
			if (AtSec(46)) Report(p, "back");
			if (AtSec(47)) Hide(p);
			if (AtSec(65)) GoBack(p);
			if (AtSec(67)) Report(p, "rejoined");
			if (AtSec(69)) Console.Printf("GPDONE");
			return;
		}
		if (mode == "fight")
		{
			if (AtSec(3)) { Report(p, "untouched"); home = p.pos; }
			if (AtSec(6)) Provoke(p);
			if (AtSec(40)) Report(p, "fighting");
			if (AtSec(42)) Hide(p);
			if (AtSec(75)) Report(p, "after");
			if (AtSec(77)) Console.Printf("GPDONE");
			return;
		}
		if (mode == "herd")
		{
			if (AtSec(3)) { Report(p, "untouched"); home = p.pos; }
			if (AtSec(6)) Hurt(p);
			if (AtSec(8)) Hide(p);
			if (AtSec(45)) Report(p, "away");
			if (AtSec(46)) GoBack(p);
			if (AtSec(48)) Report(p, "rejoined");
			if (AtSec(50)) Console.Printf("GPDONE");
			return;
		}
		if (mode == "load")
		{
			if (AtSec(3)) Report(p, "loaded");
			if (AtSec(55)) Report(p, "after6");
			if (AtSec(60)) Act(p, true);
			if (AtSec(64)) { Report(p, "cleared"); LevelLocals.MakeAutoSave(); }
			if (AtSec(72)) Console.Printf("GPDONE");
			return;
		}
		if (AtSec(3)) { Report(p, "untouched"); home = p.pos; if (mode == "wild") LevelLocals.MakeAutoSave(); }
		if (AtSec(10)) Act(p, false);
		if (AtSec(14)) Report(p, "marked");
		if (mode == "town")
		{
			if (AtSec(55)) Report(p, "day");
			if (AtSec(90)) Hide(p);
			if (AtSec(100)) GoBack(p);
			if (AtSec(102)) Report(p, "night2");
			if (AtSec(104)) Console.Printf("GPDONE");
			return;
		}
		if (AtSec(55)) { Report(p, "after18"); LevelLocals.MakeAutoSave(); }
		if (AtSec(62)) Act(p, true);
		if (AtSec(66)) { Report(p, "cleared"); LevelLocals.MakeAutoSave(); }
		if (AtSec(74)) Console.Printf("GPDONE");
	}
}
