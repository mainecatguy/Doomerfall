version "4.14"

// Test only (run_real.py). In a real converted dungeon: finds the map's own DFAction records of types 31, 11 and 12,
// logs each one's row (flag, trigger, index, axis, LoadID, position), moves the player to it and sets it off through
// its own trigger type (a chained record, trigger 0, through the record that chains to it). Then a synchronized
// autosave. With LOADRUN (after loading that autosave) it sets off the type 31 records again.
// Prints DRREC, DRFIRE, DRCASE and "DRDONE". Daggerfall's side (-dfactiontest) is checked from its log.

class DAReal : EventHandler
{
	const LOADRUN = @LOADRUN@;
	int timer, step, passed, failed;
	bool done, listed, reloaded;
	Array<DFAction> todo;

	static int SourceFor(int trig)
	{
		switch (trig)
		{
			case DFAction.TR_WALKON: return DFAction.FROM_WALKON;
			case DFAction.TR_WALKINTO: return DFAction.FROM_WALKINTO;
			case DFAction.TR_ATTACK: return DFAction.FROM_ATTACK;
			case DFAction.TR_DOOR: return DFAction.FROM_DOOR;
		}
		return DFAction.FROM_DIRECT; // direct (use), 6, multi and collide 9 all take a direct use
	}

	DFAction Root(DFAction a)
	{
		// A chained record (no trigger of its own) is set off by the record that chains to it.
		if (a.trigger != DFAction.TR_NONE) return a;
		let it = ThinkerIterator.Create("DFAction");
		DFAction b;
		while (b = DFAction(it.Next())) if (b.nextAction == a && b.trigger != DFAction.TR_NONE) return b;
		return a;
	}

	void Report(bool ok, String what)
	{
		if (ok) passed++; else failed++;
		Console.Printf("DRCASE %s %s", ok ? "pass" : "FAIL", what);
	}

	override void WorldTick()
	{
		if (done || !playeringame[0] || !players[0].mo) return;
		let p = players[0].mo;
		p.bNOTARGET = true;
		bool inside = level.MapName.Left(3) ~== "DDS" || level.MapName ~== "MAP01";
		if (LOADRUN && !reloaded) { reloaded = true; listed = false; todo.Clear(); step = 0; timer = -35 * 4; passed = 0; failed = 0; } // the load restored the take run's handler
		if (LOADRUN && timer < 0) { timer++; return; } // a few seconds for Daggerfall after the load
		if (!inside || (!LOADRUN && (CVar.FindCVar("dd_sync_df_phase").GetInt() != 3 || level.maptime < 70))) return;
		if (!listed)
		{
			listed = true;
			let it = ThinkerIterator.Create("DFAction");
			DFAction a;
			while (a = DFAction(it.Next()))
			{
				if (a.flag != 31 && a.flag != 11 && a.flag != 12) continue;
				Console.Printf("DRREC map=%s flag=%d trigger=%d index=%d axis=%d loadid=%d id=%d at %.0f,%.0f,%.0f", level.MapName, a.flag, a.trigger, a.index, a.axis, a.loadId, a.id, a.pos.x, a.pos.y, a.pos.z);
				Report(a.loadId != 0, String.Format("record %d (type %d) has its LoadID", a.id, a.flag));
				if (a.flag == 31 || !LOADRUN) todo.Push(a);
			}
			Report(todo.Size() > 0, "the map has records of these types");
		}
		timer++;
		if (timer % (35 * 6) != 35) return;
		if (step < todo.Size())
		{
			let a = todo[step++];
			let r = Root(a);
			p.SetOrigin(r.pos + (0, 0, 0), false); // stand at the record that is set off
			p.vel = (0, 0, 0);
			int before = a.activationCount;
			r.Receive(p, SourceFor(r.trigger));
			Console.Printf("DRFIRE flag=%d id=%d via record %d trigger %d: activations %d -> %d", a.flag, a.id, r.id, r.trigger, before, a.activationCount);
			Report(a.activationCount == before + 1, String.Format("record %d (type %d) ran through its own trigger", a.id, a.flag));
			return;
		}
		if (!LOADRUN && step == todo.Size())
		{
			step++;
			Console.Printf("DRSAVE autosave");
			LevelLocals.MakeAutoSave();
			return;
		}
		done = true;
		Console.Printf("DRRESULT passed=%d failed=%d", passed, failed);
		Console.Printf("DRDONE %s", failed == 0 ? "passed" : "failed");
	}
}
