version "4.14"

// Find NPC from Doom's title (title.py). In Privateer's Hold after New Game, uses the exit door (as
// tools/demo_combined/walk.zs does), then stands in a Gothway Garden street. After a while there with no menu open (the
// driver sends its real N key in that time), runs whatever N is bound to, once. ZScript may run a console command only
// from menu code, hence the one-frame menu.
class FNTitle : StaticEventHandler
{
	static const double EXITDATA[] = { @EXIT@ };
	int phase, timer;
	ui int calm;
	ui bool pressed;

	override void UiTick()
	{
		if (pressed || phase != 3) return;
		calm = gamestate == GS_LEVEL && Menu.GetCurrentMenu() == null ? calm + 1 : 0;
		if (calm < 35 * 15) return;
		pressed = true;
		Menu.SetMenu("FNTitlePressN");
	}

	override void WorldTick()
	{
		if (!playeringame[0] || !players[0].mo) return;
		let p = players[0].mo;
		p.bNOTARGET = true;
		players[0].cheats |= CF_GODMODE;
		timer++;
		bool town = level.MapName.Left(3) ~== "DDT";
		switch (phase)
		{
		case 0: // The New Game arrival in the dungeon, with Daggerfall in play. (demo.py gives no exit: its demo starts in the town.)
			if (town && EXITDATA[3] == 0 && EXITDATA[4] == 0) { phase = 3; timer = 0; Console.Printf("FNSTREET"); break; }
			if (!(level.MapName ~== "MAP01") || CVar.FindCVar("dd_sync_df_phase").GetInt() != 3) { timer = 0; break; }
			if (timer < 35 * 3) break;
			p.SetOrigin((EXITDATA[0] + EXITDATA[3] * 40, EXITDATA[1] + EXITDATA[4] * 40, EXITDATA[2]), false);
			p.angle = atan2(-EXITDATA[4], -EXITDATA[3]);
			p.vel = (0, 0, 0);
			p.pitch = 0;
			phase = 1; timer = 0;
			break;
		case 1: // Use the exit door.
			if (timer == 8 || timer % 140 == 139) CVar.FindCVar("dd_tm_use").SetInt(1);
			if (town) { phase = 2; timer = 0; Console.Printf("FNTOWN %s", level.MapName); }
			break;
		case 2: // Gothway Garden's streets are on the same map.
			if (timer < 35 * 3) break;
			p.SetOrigin((3400, -6600, p.GetZAt(3400, -6600, 0, GZF_ABSOLUTEPOS)), false);
			p.vel = (0, 0, 0);
			phase = 3; timer = 0;
			Console.Printf("FNSTREET");
			break;
		}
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
