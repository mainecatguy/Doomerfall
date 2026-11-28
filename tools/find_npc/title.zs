version "4.14"

// Find NPC from Doom's title (title.py): once the new character has stood in the game for a while with no menu open,
// runs whatever N is bound to, once. ZScript may run a console command only from menu code, hence the one-frame menu.
class FNTitle : StaticEventHandler
{
	ui int calm;
	ui bool pressed;

	override void UiTick()
	{
		if (pressed) return;
		bool playing = gamestate == GS_LEVEL && (level.MapName ~== "MAP01" || level.MapName.Left(3) ~== "DDS") && Menu.GetCurrentMenu() == null && level.maptime > 70;
		calm = playing ? calm + 1 : 0;
		if (calm < 175) return;
		pressed = true;
		Menu.SetMenu("FNTitlePressN");
	}

	override void WorldTick()
	{
		if (!playeringame[0] || !players[0].mo) return;
		players[0].mo.bNOTARGET = true;
		players[0].cheats |= CF_GODMODE;
	}
}

class FNTitlePressN : GenericMenu
{
	bool done;

	override void Drawer()
	{
		if (done) return;
		done = true;
		String cmd = Bindings.GetBinding(0x31); // Doom's key code for N
		Console.Printf("FNKEY N=[%s] map=%s", cmd, level.MapName);
		Close();
		if (cmd != "") OptionMenuItemSafeCommand(new("OptionMenuItemSafeCommand")).Init("", cmd).MenuEvent(Menu.MKEY_MBYes, false);
	}
}
