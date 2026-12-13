version "4.10"

// Test only: screenshots of a lockpick target's pop (DoomerfallLockpick.zs, POP_TICS) on consecutive tics.
// Starts one attempt with two targets at 95% (wide targets), places the pick when the chevron is over a white target,
// and from the tic a target turns green takes one screenshot per tic for SHOTS tics: the first target (others remain)
// and the second (the lock opens; the ring stays until the pop ends). Logs "LPANIM shot <n> target <t> tic <k>" for
// each, where tic k = 0 is the tic the target turned green. Run with cl_capfps 1 so each frame is one tic.
class LPAnim : EventHandler
{
	const SHOTS = 15;
	int shot, placedAt, target, since, lastLit;
	bool started;

	override void WorldTick()
	{
		if (level.maptime < 20) return;
		let h = DoomerfallLockpick(EventHandler.Find("DoomerfallLockpick"));
		if (!h) return;
		if (!started) { started = true; since = -1; EventHandler.SendNetworkEvent("dflp_start", 95, 7, 2); return; }
		let g = h.game ? h.game : h.fading;
		if (since >= 0)
		{
			if (since < SHOTS)
			{
				level.MakeScreenShot();
				Console.Printf("LPANIM shot %d target %d tic %d", ++shot, target, since);
				since++;
				return;
			}
			since = -1;
			if (target == 2) { Console.Printf("LPANIM done %d shots", shot); return; }
		}
		if (!g) return;
		int lit = 0;
		for (int i = 0; i < g.targets; i++) if (g.lit[i]) lit++;
		if (lit > lastLit) { lastLit = lit; target = lit; since = 0; level.MakeScreenShot(); Console.Printf("LPANIM shot %d target %d tic %d", ++shot, target, since++); return; }
		if (!h.game || level.maptime < placedAt + 3) return;
		for (int i = 0; i < g.targets; i++)
		{
			if (!g.lit[i] && g.Off(g.pointer, i) <= g.arc / 2 - 4)
			{
				if (lit == 0 && shot == 0) { level.MakeScreenShot(); Console.Printf("LPANIM shot %d before", ++shot); }
				EventHandler.SendNetworkEvent("dflp_place");
				placedAt = level.maptime;
				return;
			}
		}
	}
}
