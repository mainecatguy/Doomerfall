version "4.14"

// Weapon mods paired test (tools/weapon_mods/paired_buy.py): once Daggerfall's Use has handed a weapon mod pack to Doom,
// fits it to the gun in hand with DRLA's own mod pack use (used twice: the first use asks, the second fits it), as a
// player would from the inventory bar, then logs the gun's mod tokens. Test only.
class WMApply : StaticEventHandler
{
	int seenAt, step;
	bool done;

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

	override void WorldTick()
	{
		let p = players[0].mo;
		if (done || !p || !players[0].ReadyWeapon) return;
		let pack = p.FindInventory("RLPowerModItem");
		if (step == 0)
		{
			if (!pack) return;
			seenAt = level.maptime;
			step = 1;
			Console.Printf("WMAPPLY pack in Doom's inventory, gun in hand %s:%s", players[0].ReadyWeapon.GetClassName(), Mods(p));
			return;
		}
		int t = level.maptime - seenAt;
		if ((step == 1 && t >= 35) || (step == 2 && t >= 105))
		{
			bool used = pack ? p.UseInventory(pack) : false;
			Console.Printf("WMAPPLY use %d of the pack: %s, still carried %d", step, used ? "used" : "not used", p.CountInv("RLPowerModItem"));
			step++;
		}
		else if (step == 3 && t >= 175)
		{
			Console.Printf("WMAPPLY after: gun in hand %s:%s", players[0].ReadyWeapon.GetClassName(), Mods(p));
			Console.Printf("WMAPPLY done");
			done = true;
		}
	}
}
