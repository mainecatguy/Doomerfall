version "4.10"

// Test only: drives the lockpicking minigame (mods/doomerfall DoomerfallLockpick.zs) on any map, without Daggerfall.
// It places the pick with the menu's own network event ("dflp_place") and quits with the menu's Escape event
// ("dflp_cancel" 1), judged against the pointer as it stands (the event is handled next tic, before the game moves).
// Cases:
//   0 three targets: three hits, each target turns green, the lock opens
//   1 one target, 2 retries, 2 picks: three misses break a pick (result break, targets reset, retries back), then a hit
//   2 one target, no retries, one pick: a miss breaks the last pick (result miss)
//   3 damage does not stop it: the player is hurt, then a hit opens the lock
//   4 pushed out of reach of the door: cancel
//   5 Escape: cancel
//   6 input is taken: Fire, Use and walking held through the attempt fire nothing and move nothing; then a hit
//   7 five targets at 5%: never overlapping, all hit
//   8 two targets, 1 retry: placing on a green target is a miss (uses the retry), then the other target opens it
// It also checks that every attempt's menu opened without pausing the game. Prints LPTEST lines and finally
// "LPTEST done <passed>/<total>".

class LPTestPresser : Thinker
{
	bool hold;	// Fire, Use and forward, every tic
	override void Tick() { if (hold) { players[0].cmd.buttons |= BT_ATTACK | BT_USE; players[0].cmd.forwardmove = 12800; } }
}

class LPTest : EventHandler
{
	LPTestPresser presser;
	int step, wait, passed, total, age, places, menusSeen, menusWanted;
	Array<String> expect;	// results still to come for this case, in order
	int ammoBefore, healthBefore;
	vector3 home;
	bool caseOk;
	ui int lastMenuSerial;

	override void NetworkProcess(ConsoleEvent e)
	{
		if (e.Name == "lptest_menu") { menusSeen++; return; }
		if (e.Name.Left(12) != "dflp_result:") return;
		Array<String> f;
		e.Name.Split(f, ":");
		String got = f.Size() > 2 ? f[2] : "?";
		String want = expect.Size() ? expect[0] : "nothing";
		if (expect.Size()) expect.Delete(0);
		if (got != want) caseOk = false;
		Console.Printf("LPTEST case %d result %s (expected %s)", step, got, want);
		if (expect.Size()) return;
		let pmo = players[0].mo;
		int ammo = pmo.CountInv("Clip");
		if (ammo != ammoBefore) { caseOk = false; Console.Printf("LPTEST case %d ammo %d->%d", step, ammoBefore, ammo); }
		if (step == 3 && pmo.health >= healthBefore) { caseOk = false; Console.Printf("LPTEST case 3 the player was not hurt"); }
		if (step == 6 && (pmo.pos.xy - home.xy).Length() > 1) { caseOk = false; Console.Printf("LPTEST case 6 the player moved"); }
		total++;
		if (caseOk) passed++;
		Console.Printf("LPTEST case %d %s", step, caseOk ? "PASS" : "FAIL");
		step++;
		wait = 10;
		if (presser) presser.hold = false;
		pmo.SetOrigin(home, false);
		pmo.vel = (0, 0, 0);
		pmo.health = pmo.player.health = 100;
	}

	// Each attempt's menu: open, and the game not paused under it.
	override void UiTick()
	{
		let h = DoomerfallLockpick(EventHandler.Find("DoomerfallLockpick"));
		if (!h || !h.game || h.game.serial == lastMenuSerial) return;
		if (Menu.GetCurrentMenu() is "DoomerfallPickMenu" && menuactive == Menu.OnNoPause)
		{
			lastMenuSerial = h.game.serial;
			EventHandler.SendNetworkEvent("lptest_menu");
		}
	}

	DoomerfallPickGame Game()
	{
		let h = DoomerfallLockpick(EventHandler.Find("DoomerfallLockpick"));
		return h ? h.game : null;
	}

	void Start(int chance, int targets, int retries, int picks, String r1, String r2 = "")
	{
		expect.Clear();
		expect.Push(r1);
		if (r2.Length()) expect.Push(r2);
		caseOk = true;
		age = places = 0;
		ammoBefore = players[0].mo.CountInv("Clip");
		healthBefore = players[0].mo.health;
		menusWanted++;
		if (!presser) { presser = new("LPTestPresser"); presser.ChangeStatNum(Thinker.STAT_USER); }
		if (step % 2) EventHandler.SendNetworkEvent(String.Format("dflp_start:%d:%d:%d:%d:%d", chance, 100 + step, targets, retries, picks));
		else if (retries == 0 && picks == 1) EventHandler.SendNetworkEvent("dflp_start", chance, 100 + step, targets);
		else EventHandler.SendNetworkEvent(String.Format("dflp_start:%d:%d:%d:%d:%d", chance, 100 + step, targets, retries, picks));
		wait = -1;
	}

	// The unlit target under the pointer, or -1.
	static int Under(DoomerfallPickGame g)
	{
		for (int i = 0; i < g.targets; i++) if (!g.lit[i] && g.Off(g.pointer, i) <= g.arc / 2 - 0.01) return i;
		return -1;
	}

	// Under no target, lit or not, by a clear margin.
	static bool Clear(DoomerfallPickGame g)
	{
		for (int i = 0; i < g.targets; i++) if (g.Off(g.pointer, i) <= g.arc / 2 + 10) return false;
		return true;
	}

	static bool NoOverlap(DoomerfallPickGame g)
	{
		for (int i = 0; i < g.targets; i++)
			for (int j = i + 1; j < g.targets; j++)
				if (g.Off(g.center[j], i) < g.arc + DoomerfallPickGame.GAP - 0.01) return false;
		return true;
	}

	void Place() { EventHandler.SendNetworkEvent("dflp_place"); places++; age = -2; }

	override void WorldTick()
	{
		let pmo = players[0].mo;
		if (!pmo) return;
		if (level.maptime == 5) { home = pmo.pos; pmo.bNODAMAGE = false; }
		if (level.maptime < 20) return;
		if (wait > 0) { wait--; return; }
		if (wait == 0)
		{
			switch (step)
			{
				case 0: Start(50, 3, 0, 1, "hit"); break;
				case 1: Start(50, 1, 2, 2, "break", "hit"); break;
				case 2: Start(50, 1, 0, 1, "miss"); break;
				case 3: Start(50, 1, 0, 1, "hit"); break;
				case 4: Start(50, 1, 0, 1, "cancel"); break;
				case 5: Start(50, 2, 0, 1, "cancel"); break;
				case 6: Start(50, 1, 0, 1, "hit"); break;
				case 7: Start(5, 5, 0, 1, "hit"); break;
				case 8: Start(50, 2, 1, 1, "hit"); break;
				default:
					bool menus = menusSeen == menusWanted;
					Console.Printf("LPTEST menus %d of %d attempts %s", menusSeen, menusWanted, menus ? "PASS" : "FAIL");
					total++;
					if (menus) passed++;
					Console.Printf("LPTEST done %d/%d", passed, total);
					wait = -2;
					return;
			}
			return;
		}
		let g = Game();
		if (wait != -1 || !g) return;
		age++;
		if (age < 0) return;	// a place still on its way
		if (age == 1 && !NoOverlap(g)) { caseOk = false; Console.Printf("LPTEST case %d targets overlap", step); }
		int lit = 0;
		for (int i = 0; i < g.targets; i++) if (g.lit[i]) lit++;
		switch (step)
		{
			case 0: case 7:
				if (lit != places) { caseOk = false; Console.Printf("LPTEST case %d %d green after %d places", step, lit, places); places = lit; }
				if (Under(g) >= 0) Place();
				break;
			case 1:
				// Three misses: retries 2, 1, then the pick breaks (the targets reset with the retries back).
				if (places < 3) { if (Clear(g)) Place(); }
				else if (places == 3 && g.retriesLeft != 2) { caseOk = false; Console.Printf("LPTEST case 1 retries %d after the break", g.retriesLeft); places++; }
				else if (Under(g) >= 0) Place();
				break;
			case 2: if (Clear(g)) Place(); break;
			case 3:
				if (age == 8 && places == 0) pmo.DamageMobj(null, null, 5, 'None', DMG_NO_ARMOR);
				else if (age > 8 && Under(g) >= 0) Place();
				break;
			case 4: if (age == 8) pmo.SetOrigin(pmo.pos + (200, 0, 0), false); break;
			case 5: if (age == 8) EventHandler.SendNetworkEvent("dflp_cancel", 1); break;
			case 6:
				if (places == 0 && age < 40) presser.hold = true;
				else { presser.hold = false; if (Under(g) >= 0) Place(); }
				break;
			case 8:
				// Hit one target, then place on it again (a miss), then hit the other.
				if (places == 0) { if (Under(g) >= 0) Place(); }
				else if (places == 1)
				{
					for (int i = 0; i < g.targets; i++) if (g.lit[i] && g.Off(g.pointer, i) <= g.arc / 2 - 0.01) { Place(); break; }
				}
				else if (places == 2 && g.retriesLeft != 0) { caseOk = false; Console.Printf("LPTEST case 8 a green target did not use the retry"); places++; }
				else if (Under(g) >= 0) Place();
				break;
		}
	}
}
