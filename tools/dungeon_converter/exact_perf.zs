// Test only (tools/dungeon_converter/exact_perf.py): on @MAP@ (the launch map), reports the time from engine start to
// the first tic, counts rendered frames for @SECONDS@ s while the player turns in place, then makes an autosave.
class DDExactPerf : StaticEventHandler
{
	int tics, phase;	// phase: 0 not there yet, 2 settling on the target map, 3 measuring, 4 saved
	double loadMs;
	int mapTics;
	ui int frames;
	ui double firstMs, lastMs, worstMs;
	ui int seenPhase;
	ui Array<double> gaps;

	override void WorldLoaded(WorldEvent e)
	{
		if (phase == 0 && level.MapName ~== "@MAP@")
		{
			loadMs = MSTimeF();
			Console.Printf("EXACTPERF loaded %s ms_since_start %.0f sectors %d lines %d", level.MapName, loadMs, level.Sectors.Size(), level.Lines.Size());
			phase = 2;
			mapTics = 0;
		}
	}

	override void WorldTick()
	{
		tics++;
		if (phase < 2) return;
		mapTics++;
		if (mapTics == 1) Console.Printf("EXACTPERF first_tic ms_since_start %.0f", MSTimeF());
		let mo = players[consoleplayer].mo;
		if (mo) mo.A_SetAngle(mo.angle + 2, SPF_INTERPOLATE);
		if (phase == 2 && mapTics == 70) phase = 3;
		else if (phase == 3 && mapTics == 70 + 35 * @SECONDS@) { phase = 4; level.MakeAutoSave(); Console.Printf("EXACTPERF autosave requested"); }
		else if (phase == 4 && mapTics == 70 + 35 * @SECONDS@ + 70) Console.Printf("EXACTPERF done");
	}

	override void RenderOverlay(RenderEvent e)
	{
		double now = MSTimeF();
		if (phase == 3)
		{
			if (seenPhase != 3) { seenPhase = 3; firstMs = now; frames = 0; worstMs = 0; gaps.Clear(); }
			else { double gap = now - lastMs; gaps.Push(gap); if (gap > worstMs) worstMs = gap; frames++; }
		}
		else if (seenPhase == 3)
		{
			seenPhase = phase;
			double s = (lastMs - firstMs) / 1000;
			int over50 = 0;
			for (int i = 0; i < gaps.Size(); i++) if (gaps[i] > 50) over50++;
			Console.Printf("EXACTPERF fps %.1f frames %d seconds %.2f worst_frame_ms %.1f frames_over_50ms %d", s > 0 ? frames / s : 0, frames, s, worstMs, over50);
		}
		lastMs = now;
	}
}
