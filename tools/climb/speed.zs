// Climb speed against the Speed attribute (test only; tools/climb/run_test.py part 4). The test plays Daggerfall's side
// of the bridge and writes a character sheet for each case in turn, so the real path runs: the sheet's Speed, the
// DoomerfallAttributeEffects item's GetSpeedFactor, the climb chances and Climbing effect from dd_climb.cpp.
// The game's own player class runs (DoomPlayer stock, DRLA's player with DRLA), so no player subclass drives input.
// Instead this handler runs just before DoomerfallClimb each tic (SetOrder), sets the player's command, and calls the
// player's own MovePlayer, which walks exactly as a held key does (TweakSpeeds, the class's ForwardMove, every
// inventory speed factor). For each case: wait for its sheet, walk on flat floor and measure the top speed, then push
// into the 192-unit wall, climb, and measure. Prints "CLIMBSPEED speed=<n> enh=<0|1> walk=<u/tic> climb=<u/tic>".
class ClimbSpeedHarness : StaticEventHandler
{
	const WalkMove = 6400; // 0x19 * 256: a walking forward move
	const Cases = 5;
	int cs, lt, startTic, waited;
	double x0, z0, walk;
	bool done;

	override void OnRegister() { SetOrder(-1000); lt = -1; } // before DoomerfallClimb (order 0) reads the command

	// Cases, in the order run_test.py writes their sheets: Speed 0, 50, 100; Speed 0 and 100 with a Climbing effect.
	int CaseSpeed(int c) { static const int s[] = { 0, 50, 100, 0, 100 }; return s[c]; }
	bool CaseEnh(int c) { return c >= 3; }

	DoomerfallClimb Climb() { return DoomerfallClimb(StaticEventHandler.Find("DoomerfallClimb")); }

	bool Climbing()
	{
		let c = Climb();
		return c && c.st[0] && c.st[0].climbing && !c.st[0].slipping;
	}

	// The case's sheet has arrived: its Speed, its Climbing effect, the climb chances, and the effects item.
	bool SheetReady(PlayerPawn mo)
	{
		let c = Climb();
		return c && c.Active() && c.enhanced == CaseEnh(cs) && DoomerfallRules.Stat(DoomerfallRules.StatSpeed) == CaseSpeed(cs)
			&& mo.FindInventory("DoomerfallAttributeEffects");
	}

	void Place(PlayerPawn mo, double x, double y)
	{
		let c = Climb();
		if (c && c.st[0]) c.EndClimb(mo, c.st[0]);
		mo.SetOrigin((x, y, mo.GetZAt(x, y, 0, GZF_ABSOLUTEPOS)), false);
		mo.angle = 0;
		mo.pitch = 0;
		mo.vel = (0, 0, 0);
	}

	override void WorldTick()
	{
		let mo = players[0].mo;
		if (done || !mo || CVar.FindCVar("climbtest_part").GetInt() != 4) return;
		mo.bInvulnerable = true;
		if (level.maptime < 6) return;
		int fwd = WalkMove;
		if (lt < 0) // waiting for the case's sheet
		{
			// The engine says "rules off" on this test map (not a generated Daggerfall map); the climb runs only with
			// rules on, so say it as the engine would on a Daggerfall map.
			if (level.maptime % 35 == 6) EventHandler.SendNetworkEvent("dfi_rules:1");
			fwd = 0;
			if (SheetReady(mo)) { lt = 0; Place(mo, 40, 600); startTic = -1; } // a clear 950-unit run along y = 600
			else if (++waited == 35 * 20) { Console.Printf("CLIMBSPEED sheet never arrived for case %d", cs); done = true; }
		}
		else
		{
			lt++;
			// Walking: top speed from tic 60 to 80 (within 0.3% of the limit by then).
			if (lt == 60) x0 = mo.pos.x;
			else if (lt == 80)
			{
				walk = (mo.pos.x - x0) / 20;
				Place(mo, 480, 512); // in front of the 192-unit wall at x = 512
				fwd = 0;
			}
			else if (lt > 80)
			{
				if (startTic < 0 && Climbing()) startTic = lt;
				// Climbing: tics 2 to 22 of the climb (below the wall's top even at Speed 100 with a Climbing effect).
				if (startTic >= 0 && lt == startTic + 2) z0 = mo.pos.z;
				if ((startTic >= 0 && lt == startTic + 22) || lt > 400)
				{
					double climb = startTic >= 0 ? (mo.pos.z - z0) / 20 : -1;
					Console.Printf("CLIMBSPEED speed=%d enh=%d walk=%.4f climb=%.4f", CaseSpeed(cs), CaseEnh(cs) ? 1 : 0, walk, climb);
					fwd = 0;
					lt = -1;
					waited = 0;
					if (++cs >= Cases) { done = true; Console.Printf("CLIMBTEST part4 done"); }
				}
			}
		}
		let p = players[0];
		p.cmd.forwardmove = fwd;
		p.cmd.sidemove = 0;
		p.cmd.buttons = 0;
		p.cmd.yaw = 0;
		p.cmd.pitch = 0;
		if (fwd != 0 && !Climbing()) mo.MovePlayer();
	}
}
