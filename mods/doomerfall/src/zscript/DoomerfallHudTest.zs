// Test only (+set dd_hudrects 1, tools/hud/): logs every rectangle the Doomerfall HUD drew, once each time it changes.
// Lines: "DDHUD <screen width>x<screen height> <element> <x> <y> <width> <height>". Registered after the HUD's handlers,
// so it reads the whole frame.
class DoomerfallHudTest : StaticEventHandler
{
	ui Map<String, String> seen;

	override void RenderOverlay(RenderEvent e)
	{
		let hud = DoomerfallHud(StaticEventHandler.Find("DoomerfallHud"));
		let on = CVar.FindCVar("dd_hudrects");
		if (!hud || !on || !on.GetBool()) return;
		hud.keepRects = true;
		for (int i = 0; i < hud.rects.Size(); i++)
		{
			String line = String.Format("%dx%d %s", Screen.GetWidth(), Screen.GetHeight(), hud.rects[i]);
			if (seen.CheckKey(line)) continue;
			seen.Insert(line, "1");
			Console.PrintfEx(PRINT_LOG, "DDHUD %s", line);
		}
		hud.rects.Clear();
	}
}
