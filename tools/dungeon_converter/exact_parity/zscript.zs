version "4.10"

// Test only (exact_parity.py): asks UZDoom's real collision whether a body fits at listed points.
// Does nothing unless a DFXPARITY lump is loaded. Each answer: DFXQ <index> <fits> <floorz> <ceilingz> <blocking line or -1>.

class DFExactParityProbe : Actor
{
	Default { +NOGRAVITY; +SOLID; +THRUACTORS; }
	States { Spawn: TNT1 A -1; Stop; }
}

class DFExactParity : EventHandler
{
	const PerTic = 4000;
	Array<double> qx, qy, qz;
	double radius, height, step;
	DFExactParityProbe probe;
	int at, wait;
	bool active;

	override void WorldLoaded(WorldEvent e)
	{
		int lump = Wads.CheckNumForName("DFXPARITY", Wads.ns_global);
		if (lump < 0 || e.IsSaveGame) return;
		Array<String> lines;
		Wads.ReadLump(lump).Split(lines, "\n");
		for (int i = 0; i < lines.Size(); i++)
		{
			Array<String> p;
			lines[i].Split(p, " ");
			if (p.Size() < 4) continue;
			if (p[0] == "B") { radius = p[1].ToDouble(); height = p[2].ToDouble(); step = p[3].ToDouble(); }
			else if (p[0] == "Q") { qx.Push(p[1].ToDouble()); qy.Push(p[2].ToDouble()); qz.Push(p[3].ToDouble()); }
		}
		probe = DFExactParityProbe(Actor.Spawn("DFExactParityProbe", (0, 0, 0)));
		probe.A_SetSize(radius, height);
		probe.MaxStepHeight = step;
		probe.MaxDropoffHeight = 32767;
		for (int i = 0; i < MAXPLAYERS; i++) if (playeringame[i] && players[i].mo) players[i].mo.bSOLID = false;
		Console.Printf("DFXSTART %d", qx.Size());
		active = true;
		wait = 5;
	}

	override void WorldTick()
	{
		if (!active) return;
		if (wait > 0) { wait--; return; }
		for (int n = 0; n < PerTic && at < qx.Size(); n++, at++)
		{
			FCheckPosition tm;
			probe.SetOrigin((qx[at], qy[at], qz[at]), false);
			probe.BlockingLine = null;
			bool fits = probe.CheckPosition((qx[at], qy[at]), false, tm);
			Console.Printf("DFXQ %d %d %.1f %.1f %d", at, fits ? 1 : 0, tm.floorz, tm.ceilingz, probe.BlockingLine ? probe.BlockingLine.Index() : -1);
		}
		if (at >= qx.Size()) { active = false; Console.Printf("DFXDONE"); }
	}
}
