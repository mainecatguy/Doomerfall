// Test hook (+set dd_modcompat_test 1; tools/modcompat/run_modcompat.py). Once the player has been on a map for 3 s, logs
// what DRLA alone decides (player class, status bar, the HUD state, weapons, which classes replace stock Doom's); at 50 s
// it gives a Schism spell weapon and a Walpurgis Druid weapon, raises each, and logs whether the player holds and readies
// it. Lines start with "modcompat:" and go through DDLog.Debug (log files only).
class DoomerfallModCompatTest : StaticEventHandler
{
	const Wait = 105;
	const GiftWait = 1750;
	static const String Stock[] = { "Pistol", "Shotgun", "Chaingun", "Clip", "Shell", "Stimpack", "Medikit", "GreenArmor",
		"Backpack", "ZombieMan", "ShotgunGuy", "DoomImp", "Demon", "Cacodemon", "BaronOfHell", "Cyberdemon" };
	static const String Gifts[] = { "Frostmancy", "Baselard" };
	int seen, step;
	Weapon before;

	override void WorldTick()
	{
		let flag = CVar.FindCVar("dd_modcompat_test");
		if (!flag || flag.GetInt() != 1 || step > 2 * Gifts.Size() + 1) return;
		let mo = players[consoleplayer].mo;
		if (!mo || level.MapName ~== "TITLEMAP") return;
		seen++;
		if (seen == Wait) Report(mo);
		int at = seen - GiftWait;  // after tools/no_class's probe, which kicks with the fist, has finished its checks
		if (at <= 0 || at % 70) return;
		int k = step / 2;
		if (k >= Gifts.Size()) { if (before) players[consoleplayer].PendingWeapon = before; step++; return; }
		if (step % 2 == 0) Give(mo, Gifts[k]); else Check(mo, Gifts[k]);
		step++;
	}

	void Report(PlayerPawn mo)
	{
		before = players[consoleplayer].ReadyWeapon;
		String weapons = "";
		for (let i = mo.Inv; i; i = i.Inv) if (i is "Weapon") weapons = weapons .. " " .. i.GetClassName();
		DDLog.Debug(String.Format("modcompat: map %s class %s statusbar %s hud %d skill %d ready %s weapons [%s ]", level.MapName,
			mo.GetClassName(), StatusBar ? StatusBar.GetClassName() : 'none', Actor.DD_HudState(), CVar.GetCVar("skill").GetInt(),
			before ? before.GetClassName() : 'none', weapons));
		String rep = "";
		for (int i = 0; i < Stock.Size(); i++)
		{
			class<Actor> c = Stock[i];
			rep = rep .. " " .. Stock[i] .. "=" .. (c ? String.Format("%s", Actor.GetReplacement(c).GetClassName()) : "missing");
		}
		DDLog.Debug("modcompat: replacements" .. rep);
		String inv = "";
		for (let i = mo.Inv; i; i = i.Inv) inv = inv .. " " .. i.GetClassName();
		DDLog.Debug("modcompat: inventory" .. inv);
	}

	void Give(PlayerPawn mo, String name)
	{
		class<Weapon> c = name;
		if (!c) { DDLog.Debug("modcompat: give " .. name .. " missing-class"); return; }
		bool given = mo.GiveInventory(c, 1);
		let w = Weapon(mo.FindInventory(c));
		if (w) players[consoleplayer].PendingWeapon = w;
		DDLog.Debug(String.Format("modcompat: give %s given %d held %d", name, given, w != null));
	}

	void Check(PlayerPawn mo, String name)
	{
		let r = players[consoleplayer].ReadyWeapon;
		DDLog.Debug(String.Format("modcompat: raised %s held %d ready %s", name, mo.FindInventory(name) != null, r ? r.GetClassName() : 'none'));
	}
}
