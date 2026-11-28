// Test only (+set dd_hudrects 1, tools/hud/): logs every rectangle the Doomerfall HUD drew, once each time it changes.
// Lines: "DDHUD <screen width>x<screen height> <element> <x> <y> <width> <height>". Registered after the HUD's handlers,
// so it reads the whole frame.
class DoomerfallHudTest : StaticEventHandler
{
	ui Array<String> seen;

	bool coloured; // A message with Doom's colour codes has been printed.

	// dd_hudlongnames: 1 everyday 25-character names, 2 the widest 25 characters, 3 far longer than the HUD has room for.
	override void WorldTick()
	{
		let which = CVar.FindCVar("dd_hudlongnames");
		if (!which || which.GetInt() < 1 || which.GetInt() > 3) return;
		if (!coloured) Console.Printf("Colour codes: \cgred \c[Gold]gold\c- plain.");
		coloured = true;
		static const String Guns[] = { "Experimental Plasma Rifle", "WWWWWWWWWWWWWWWWWWWWWWWWW", "Experimental Plasma Rifle of the Twelfth Imperial Legion" };
		static const String Ammo[] = { "Daedric Hollow Point Ammo", "MMMMMMMMMMMMMMMMMMMMMMMMM", "Daedric Hollow Point Ammunition of the Twelfth Imperial Legion" };
		let gun = players[consoleplayer].ReadyWeapon;
		if (!gun) return;
		gun.SetTag(Guns[which.GetInt() - 1]);
		let tiers = DoomerfallAmmoTiers.Get();
		if (tiers && tiers.loadedTier >= 0) tiers.loadedName = Ammo[which.GetInt() - 1];
		else if (gun.Ammo2) gun.Ammo2.SetTag(Ammo[which.GetInt() - 1]);
		else if (gun.Ammo1) gun.Ammo1.SetTag(Ammo[which.GetInt() - 1]);
	}

	override void RenderOverlay(RenderEvent e)
	{
		let hud = DoomerfallHud(StaticEventHandler.Find("DoomerfallHud"));
		let on = CVar.FindCVar("dd_hudrects");
		if (!hud || !on || !on.GetBool()) return;
		hud.keepRects = true;
		for (int i = 0; i < hud.rects.Size(); i++)
		{
			String line = String.Format("%dx%d %s", Screen.GetWidth(), Screen.GetHeight(), hud.rects[i]);
			if (seen.Find(line) < seen.Size()) continue;
			seen.Push(line);
			Console.PrintfEx(PRINT_LOG, "DDHUD %s", line);
		}
		hud.rects.Clear();
	}
}
