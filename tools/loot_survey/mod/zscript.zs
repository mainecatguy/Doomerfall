version "4.10"

// Survey-only handler for tools/loot_survey (never shipped). Logs every loose
// pickup on a map, then breaks the supply crates and logs what came out.
class LootSurveyHandler : EventHandler
{
	Array<Actor> seen;

	void Snapshot(String tag)
	{
		ThinkerIterator it = ThinkerIterator.Create("Actor");
		Actor a;
		while (a = Actor(it.Next()))
		{
			if (a.player || seen.Find(a) != seen.Size()) continue;
			let inv = Inventory(a);
			if (inv && inv.owner) continue;
			String cls = a.GetClassName();
			String kind = inv ? (a is "Weapon" ? "weapon" : "inv") : "actor";
			Console.Printf("LS|%s|%s|%s|%s|%d|%d|%d", tag, Level.MapName, cls, kind,
				int(a.pos.x), int(a.pos.y), a.CurSector.Index());
			seen.Push(a);
		}
	}

	override void WorldTick()
	{
		if (Level.maptime == 1)
		{
			Console.Printf("LSMAP|%s|skill %d %s|class %s|monsters %d", Level.MapName,
				G_SkillPropertyInt(SKILLP_ACSReturn), G_SkillName(),
				players[consoleplayer].mo.GetClassName(), Level.total_monsters);
		}
		else if (Level.maptime == 105)
		{
			Snapshot("map");
		}
		else if (Level.maptime == 106)
		{
			Array<Actor> crates;
			ThinkerIterator it = ThinkerIterator.Create("Actor");
			Actor a;
			while (a = Actor(it.Next()))
			{
				if (a.GetClassName() == "RLSupplyCrate") crates.Push(a);
			}
			let p = players[consoleplayer].mo;
			for (int i = 0; i < crates.Size(); i++) crates[i].DamageMobj(p, p, 1000, 'Normal', DMG_FORCED);
		}
		else if (Level.maptime == 210)
		{
			Snapshot("crate");
			Console.Printf("LSEND|%s", Level.MapName);
		}
	}
}
