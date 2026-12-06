version "4.14"

// Grid pack test harness (gridpacks.py). Daggerfall's -dfgridpacktest puts one pack 400 units east of the player and
// moves the clock. The player is notarget. A is the first tic a living monster stands within RANGE after a map or save
// was loaded. Logs "GP state WHEN" with one "GP member WHEN class living|dead health" line per monster, and acts:
//   wild: A+3 s untouched + autosave; A+10 hurt one, kill one; A+14 marked; A+55 after18 + autosave; A+62 kill the
//         rest; A+66 cleared + autosave.
//   load: A+3 loaded; A+55 after6; A+60 kill the rest; A+64 cleared + autosave.
//   town: A+3 untouched; A+10 hurt one, kill one; A+14 marked; A+55 day; A+95 night2.
//   walk: A+3 untouched; walk away and back; A+30 back (the same living pack must be here).
//   dead: 40 s after the save is up: loaded.
class GPHarness : StaticEventHandler
{
	int timer, arrived;
	const RANGE = 2500;

	override void OnRegister() { arrived = -1; }
	override void WorldLoaded(WorldEvent e) { if (e.IsSaveGame) { timer = 0; arrived = -1; } }	// not on a stitched map change

	static bool Monster(Actor mo) { return mo && mo.bISMONSTER && !mo.bFRIENDLY && !mo.player; }

	void Report(Actor p, String when)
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

	bool AtSec(int seconds) { return arrived >= 0 && timer == arrived + 35 * seconds; }

	override void WorldTick()
	{
		Actor p = players[0].mo;
		if (!p) return;
		players[0].cheats |= CF_NOTARGET;
		timer++;
		String mode = "@MODE@";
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
		if (mode == "load")
		{
			if (AtSec(3)) Report(p, "loaded");
			if (AtSec(55)) Report(p, "after6");
			if (AtSec(60)) Act(p, true);
			if (AtSec(64)) { Report(p, "cleared"); LevelLocals.MakeAutoSave(); }
			if (AtSec(72)) Console.Printf("GPDONE");
			return;
		}
		if (AtSec(3)) { Report(p, "untouched"); if (mode == "wild") LevelLocals.MakeAutoSave(); }
		if (AtSec(10)) Act(p, false);
		if (AtSec(14)) Report(p, "marked");
		if (mode == "town")
		{
			if (AtSec(55)) Report(p, "day");
			if (AtSec(95)) Report(p, "night2");
			if (AtSec(98)) Console.Printf("GPDONE");
			return;
		}
		if (AtSec(55)) { Report(p, "after18"); LevelLocals.MakeAutoSave(); }
		if (AtSec(62)) Act(p, true);
		if (AtSec(66)) { Report(p, "cleared"); LevelLocals.MakeAutoSave(); }
		if (AtSec(74)) Console.Printf("GPDONE");
	}
}
