version "4.14"

// Grid pack test harness (gridpacks.py). Daggerfall's -dfgridpacktest puts one pack 400 units east of the player and
// moves the clock. The player is notarget. A is the first tic a living monster stands within RANGE after a map or save
// was loaded. Logs "GP state WHEN" with one "GP member WHEN class living|dead health" line per monster, and acts:
//   wild: A+3 s untouched + autosave; A+10 hurt one, kill one; A+14 marked; A+55 after18 + autosave; A+62 kill the
//         rest; A+66 cleared + autosave.
//   load: A+3 loaded; A+55 after6; A+60 kill the rest; A+64 cleared + autosave.
//   town: A+3 untouched; A+10 hurt one, kill one; A+14 marked; A+55 day; A+95 night2.
//   dead: 40 s after the save is up: loaded.
class GPHarness : StaticEventHandler
{
	int timer, arrived;
	const RANGE = 2500;

	override void WorldLoaded(WorldEvent e) { timer = 0; arrived = -1; }

	static bool Monster(Actor mo) { return mo && mo.bISMONSTER && !mo.bFRIENDLY && !mo.player; }

	void State(Actor p, String when)
	{
		int living = 0, dead = 0;
		Actor mo;
		let it = ThinkerIterator.Create("Actor");
		while (mo = Actor(it.Next()))
		{
			if (!Monster(mo) || p.Distance2D(mo) > RANGE) continue;
			if (mo.health > 0) living++;
			else dead++;
			Console.Printf("GP member %s %s %s %d", when, mo.GetClassName(), mo.health > 0 ? "living" : "dead", max(mo.health, 0));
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

	bool At(int seconds) { return arrived >= 0 && timer == arrived + 35 * seconds; }

	override void WorldTick()
	{
		Actor p = players[0].mo;
		if (!p) return;
		players[0].cheats |= CF_NOTARGET;
		timer++;
		String mode = "@MODE@";
		if (mode == "dead")
		{
			if (timer == 35 * 40) { State(p, "loaded"); Console.Printf("GPDONE"); }
			return;
		}
		if (arrived < 0 && timer > 35 * 3)
		{
			Actor mo;
			let it = ThinkerIterator.Create("Actor");
			while (mo = Actor(it.Next()))
				if (Monster(mo) && mo.health > 0 && p.Distance2D(mo) <= RANGE) { arrived = timer; Console.Printf("GP pack here"); break; }
		}
		if (mode == "load")
		{
			if (At(3)) State(p, "loaded");
			if (At(55)) State(p, "after6");
			if (At(60)) Act(p, true);
			if (At(64)) { State(p, "cleared"); LevelLocals.MakeAutoSave(); }
			if (At(72)) Console.Printf("GPDONE");
			return;
		}
		if (At(3)) { State(p, "untouched"); if (mode == "wild") LevelLocals.MakeAutoSave(); }
		if (At(10)) Act(p, false);
		if (At(14)) State(p, "marked");
		if (mode == "town")
		{
			if (At(55)) State(p, "day");
			if (At(95)) State(p, "night2");
			if (At(98)) Console.Printf("GPDONE");
			return;
		}
		if (At(55)) { State(p, "after18"); LevelLocals.MakeAutoSave(); }
		if (At(62)) Act(p, true);
		if (At(66)) { State(p, "cleared"); LevelLocals.MakeAutoSave(); }
		if (At(74)) Console.Printf("GPDONE");
	}
}
