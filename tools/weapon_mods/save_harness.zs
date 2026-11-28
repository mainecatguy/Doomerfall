version "4.14"

// Weapon mods save and load test (tools/weapon_mods/paired_buy.py save / load). Test only.
// save run: once Daggerfall's Use has handed a weapon mod pack to Doom, leaves it unfitted in Doom's inventory bar, logs
//           the inventory, and asks for an autosave (Level.MakeAutoSave: the bridge's synchronized save, as a map change makes).
// load run: Doom's -dfloadtest resume loads that save; after the load this logs whether the pack is still waiting in the
//           inventory bar, then fits it to the gun in hand with DRLA's own use (twice: the first use asks) and logs the gun.
class WMSaveLoad : StaticEventHandler
{
	int seenAt, step, loadedAt;
	bool done, loaded;

	static String Mods(PlayerPawn p)
	{
		String s = "";
		for (let i = p.Inv; i; i = i.Inv)
		{
			String n = i.GetClassName();
			if (i.Amount > 0 && (n.IndexOf("PowerMod") >= 0 || n.IndexOf("ModLimit") >= 0 || n.IndexOf("ModItem") >= 0))
				s = s .. String.Format(" %s=%d", n, i.Amount);
		}
		return s;
	}

	override void WorldLoaded(WorldEvent e)
	{
		if (!e.IsSaveGame || done) return;
		loaded = true;
		loadedAt = level.maptime;
		step = 0;
		Console.Printf("WMSL loaded a save: map %s", level.MapName);
	}

	override void WorldTick()
	{
		let p = players[0].mo;
		if (done || !p || !players[0].ReadyWeapon) return;
		bool load = CVar.FindCVar("wmsl_mode").GetInt() == 2;
		let pack = p.FindInventory("RLPowerModItem");
		if (!load)
		{
			if (step == 0 && pack)
			{
				seenAt = level.maptime;
				step = 1;
				Console.Printf("WMSL before save: map %s, gun in hand %s:%s", level.MapName, players[0].ReadyWeapon.GetClassName(), Mods(p));
			}
			else if (step == 1 && level.maptime - seenAt >= 70)
			{
				step = 2;
				Console.Printf("WMSL asking for an autosave");
				Level.MakeAutoSave();
			}
			return;
		}
		if (!loaded) return;
		int t = level.maptime - loadedAt;
		if (step == 0 && t >= 70)
		{
			Console.Printf("WMSL after load: map %s, gun in hand %s:%s", level.MapName, players[0].ReadyWeapon.GetClassName(), Mods(p));
			step = pack ? 1 : 4;
			if (!pack) { Console.Printf("WMSL FAIL: no pack in Doom's inventory after the load"); Console.Printf("WMSL done"); done = true; }
		}
		else if ((step == 1 && t >= 105) || (step == 2 && t >= 175))
		{
			bool used = pack ? p.UseInventory(pack) : false;
			Console.Printf("WMSL use %d of the pack: %s, still carried %d", step, used ? "used" : "not used", p.CountInv("RLPowerModItem"));
			step++;
		}
		else if (step == 3 && t >= 245)
		{
			String after = Mods(p);
			Console.Printf("WMSL after fitting: gun in hand %s:%s", players[0].ReadyWeapon.GetClassName(), after);
			Console.Printf(after.IndexOf("PowerMod=1") >= 0 ? "WMSL PASS" : "WMSL FAIL: the pack did not fit");
			Console.Printf("WMSL done");
			done = true;
		}
	}
}
