version "4.14"

// Test only (run_paired.py). Paired run of the dungeon action records Daggerfall decides (types 11, 12, 31).
// The harness places stand-in DFAction records with the real records' values and triggers them through
// DFAction.Receive, so the real ZScript, bridge and Daggerfall paths run:
//   take: quest globals 36 (FinishedMantellanCrux) and 43 (LysandusSatisfied); a text; the riddle 5406 answered wrong
//         (its chain must stay put), then right (its chain must run); then a synchronized autosave.
//   load: after loading that autosave, the riddle's chain is still done and global 36 is triggered again.
// Daggerfall runs with -dfactiontest, which types the answers and closes the text, and logs the globals.
// Prints DLCASE lines and "DLDONE". Daggerfall's side is checked from its log by the runner.

class DAHarness : EventHandler
{
	const LOADRUN = @LOADRUN@;
	const TEXTINDEX = @TEXTINDEX@;
	const DEMORUN = @DEMO@; // the review demo: the player answers; the riddle comes back every 12 seconds until it is solved
	int phase, timer, passed, failed;
	bool done;
	DFAction g36, g43, text, riddle, next;

	void Finish()
	{
		done = true;
		Console.Printf("DLRESULT passed=%d failed=%d", passed, failed);
		Console.Printf("DLDONE %s", failed == 0 ? "passed" : "failed");
	}

	void Report(bool ok, String what)
	{
		if (ok) passed++; else failed++;
		Console.Printf("DLCASE %s %s", ok ? "pass" : "FAIL", what);
	}

	DFAction Record(int loadId, int flag, int index, int axis, DFAction nextAction)
	{
		let a = DFAction(Actor.Spawn("DFAction", players[0].mo.pos, NO_REPLACE));
		a.loadId = loadId; a.id = loadId % 1000; a.flag = flag; a.index = index; a.axis = axis;
		a.trigger = DFAction.TR_DIRECT; a.nextId = -1; a.doorId = -1;
		a.nextAction = nextAction;
		return a;
	}

	void Trigger(DFAction a)
	{
		if (a) a.Receive(players[0].mo, DFAction.FROM_DIRECT);
	}

	override void WorldTick()
	{
		if (done || !playeringame[0] || !players[0].mo) return;
		players[0].mo.bNOTARGET = true;
		if (LOADRUN && phase < 20) { if (phase == 9) { phase = 20; timer = 0; } return; } // the load restores phase 9
		if (CVar.FindCVar("dd_sync_df_phase").GetInt() != 3 || level.maptime < 35) return;
		timer++;
		switch (phase)
		{
		case 0:
			next = Record(990030, 30, 0, 0, null);
			riddle = Record(990012, 12, 6, 0, next);
			text = Record(990011, 11, TEXTINDEX, 0, null);
			g36 = Record(990036, 31, 0, 36, null);
			g43 = Record(990043, 31, 0, 43, null);
			phase = DEMORUN ? 5 : 1; timer = 0;
			break;
		case 5: // the demo
			if (timer == 35) { Trigger(g36); Trigger(g43); Trigger(text); }
			if (next.activationCount > 0) { Console.Printf("DLDEMO The riddle's chain ran: right answer."); Finish(); }
			else if (timer >= 35 * 6 && timer % (35 * 12) == 35 * 6) Trigger(riddle);
			break;
		case 1:
			if (timer == 35) { Trigger(g36); Trigger(g43); }
			if (timer == 35 * 2) Trigger(text);
			if (timer == 35 * 7) Trigger(riddle);
			if (timer == 35 * 14)
			{
				Report(next.activationCount == 0, String.Format("a wrong answer holds the riddle's chain (next ran %d times)", next.activationCount));
				Trigger(riddle);
			}
			if (timer == 35 * 21)
			{
				Report(next.activationCount == 1, String.Format("the right answer runs the riddle's chain once (next ran %d times)", next.activationCount));
				Report(riddle.activationCount == 2 && g36.activationCount == 1 && text.activationCount == 1, "each record ran once per trigger");
				Console.Printf("DLSAVE autosave");
				phase = 9; timer = 0;
				LevelLocals.MakeAutoSave();
			}
			break;
		case 9:
			if (timer == 35 * 4) Finish();
			break;
		case 20:
			if (timer == 35 * 3)
			{
				Report(next && next.activationCount == 1, "after the load the riddle's chain is still done");
				Trigger(g36);
			}
			if (timer == 35 * 7) Finish();
			break;
		}
	}
}
