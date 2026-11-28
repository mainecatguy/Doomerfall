version "4.10"

// Test only (tools/gizmos/deploy.py): on DOOM.WAD E1M1 with DRLA, DRLA X and both Doomerfall pk3s, each kit is touched by
// the player (what Daggerfall's inventory Use does through dd_items.cpp UseFromDaggerfall), which must place its anchor
// and raise the DRLA X machine; an anchor restored with amount 2 (spent) must raise a husk instead.
class GZHarness : StaticEventHandler
{
	static const String KITS[] = { "DoomerfallGizmoFabricator", "DoomerfallGizmoReviser", "DoomerfallGizmoExtractor", "DoomerfallGizmoTome", "DoomerfallGizmoShrine" };
	static const String DEVICES[] = { "DRLAX_WeaponRecycler", "DRLAX_ModReviser", "DRLAX_ModExtractor", "DRLAX_TomeOfSinsObject", "DRLAX_SkullShrineObject" };
	int passed, failed;

	void Report(bool ok, String what) { if (ok) passed++; else failed++; Console.Printf("GZCASE %s %s", ok ? "pass" : "FAIL", what); }

	static int Count(String cls)
	{
		int n = 0;
		let it = ThinkerIterator.Create(cls);
		while (it.Next()) n++;
		return n;
	}

	override void WorldTick()
	{
		let p = players[consoleplayer].mo;
		if (!p) return;
		int t = level.maptime;
		if (t == 20)
		{
			for (int i = 0; i < KITS.Size(); i++)
			{
				let k = Inventory(Actor.Spawn(KITS[i], p.Pos, NO_REPLACE));
				if (!k) { Report(false, KITS[i] .. " spawns"); continue; }
				k.Touch(p);
				Report(k.bDestroyed || !k.bSpecial, KITS[i] .. " is used up when touched");
				Report(p.CountInv(KITS[i]) == 0, KITS[i] .. " not kept in Doom's inventory");
			}
		}
		else if (t == 30)
		{
			for (int i = 0; i < KITS.Size(); i++)
			{
				Report(Count(KITS[i] .. "Anchor") == 1, KITS[i] .. " anchor placed");
				Report(Count(DEVICES[i]) == 1, DEVICES[i] .. " raised");
			}
			// A spent anchor as the location record restores it: spawned, then amount 2.
			let a = Inventory(Actor.Spawn("DoomerfallGizmoFabricatorAnchor", p.Vec3Angle(96, p.angle + 90), NO_REPLACE));
			if (a) a.Amount = 2;
		}
		else if (t == 40)
		{
			Report(Count("DoomerfallGizmoHusk") == 1 && Count("DRLAX_WeaponRecycler") == 1, "spent anchor raises a husk, not a machine");
			// The record rebuild destroys an anchor: its machine goes with it.
			let it = ThinkerIterator.Create("DoomerfallGizmoExtractorAnchor");
			let a = Actor(it.Next());
			if (a) a.Destroy();
		}
		else if (t == 45)
		{
			Report(Count("DRLAX_ModExtractor") == 0, "destroying an anchor removes its machine");
			Console.Printf("GZRESULT passed=%d failed=%d", passed, failed);
			Console.Printf("GZDONE");
		}
	}
}
