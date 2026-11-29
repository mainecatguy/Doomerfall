version "4.14"

// Outdoor quest ambush (quest_foes.py run NAME --quest C0B10Y07 --town --outdoor). The only imps outdoors are quest
// ambushes'. Every few seconds: hurt one (the quest's 'injured'), then kill it. Reports how many there are.
class QFOutdoor : EventHandler
{
	int timer, step, kills;

	static void Note(Actor mo, String what)
	{
		String n = String.Format("%s", mo.GetClassName());
		if (mo.bISMONSTER || n.IndexOf("Imp") >= 0) Console.Printf("QF %s %s at %.0f %.0f %.0f health %d tic %d", what, n, mo.pos.x, mo.pos.y, mo.pos.z, mo.health, level.maptime);
	}
	override void WorldThingSpawned(WorldEvent e) { if (e.thing && level.maptime > 2) Note(e.thing, "spawned"); }
	override void WorldThingDestroyed(WorldEvent e) { if (e.thing && level.maptime > 2) Note(e.thing, "destroyed"); }

	override void WorldTick()
	{
		if (!playeringame[0] || !players[0].mo || kills > 3) return;
		let p = players[0].mo;
		p.bNOTARGET = true;
		players[0].cheats |= CF_GODMODE;
		Actor imp, mo;
		int living = 0;
		let it = ThinkerIterator.Create("Actor");
		while (mo = Actor(it.Next()))
			if (mo.bISMONSTER && mo.health > 0 && String.Format("%s", mo.GetClassName()).IndexOf("Imp") >= 0)
			{
				if (level.maptime % 350 == 1) Console.Printf("QF imp %s", mo.GetClassName());
				living++;
				imp = mo;
			}
		// --wild: step well out of the town, so the area becomes the open wilderness.
		if (@WILD@ && level.MapName.Left(3) ~== "DDT")
		{
			if (level.maptime % (35 * 5) == 0 && CVar.FindCVar("dd_sync_df_phase").GetInt() == 3)
			{
				Console.Printf("QF leaving town from %.0f %.0f %.0f", p.pos.x, p.pos.y, p.pos.z);
				p.SetOrigin((p.pos.x, p.pos.y - 6000, p.pos.z + 64), false);
				p.vel = (0, 0, 0);
			}
			return;
		}
		if (level.maptime % 350 == 1) Console.Printf("QF outdoor map %s imps %d", level.MapName, living);
		if (!imp) { timer = 0; return; }
		if (++timer < 35 * 6) return;
		timer = 0;
		if (step++ % 2 == 0) { Console.Printf("QF hurt an imp, %d living", living); imp.DamageMobj(p, p, 3, 'None', DMG_FORCED); return; }
		Console.Printf("QF kill an imp, %d living", living);
		imp.DamageMobj(p, p, 1000, 'None', DMG_FORCED);
		if (++kills > 3) Console.Printf("QFDONE outdoor");
	}
}
