version "4.10"

// Frame time on a converted dungeon (test only, frame_time.py). After 2 s the player turns in place at the start for
// 10 s (4 degrees a tic), then runs along a slowly turning heading for 10 s. RenderOverlay takes every frame's
// interval in 0.05 ms bins. Prints "FT frames <n> median <ms> p95 <ms> mean <ms>", then FTDONE.

class FTHandler : EventHandler
{
	ui Array<int> bins; // 0.05 ms bins up to 200 ms (ui: RenderOverlay writes them)
	ui int count;
	ui double lastFrame, sum;
	ui bool reported;

	override void RenderOverlay(RenderEvent e)
	{
		double now = MSTimeF();
		if (!reported && level.time >= 770)
		{
			reported = true;
			if (count > 0) Console.Printf("FT frames %d median %.2f p95 %.2f mean %.2f", count, Quantile(0.5), Quantile(0.95), sum / count);
			Console.Printf("FTDONE");
		}
		if (!reported && level.time > 70 && lastFrame > 0)
		{
			if (bins.Size() == 0) bins.Resize(4000);
			double d = now - lastFrame;
			bins[clamp(int(d / 0.05), 0, 3999)]++;
			count++; sum += d;
		}
		lastFrame = now;
	}

	ui double Quantile(double q)
	{
		int want = int(count * q), seen = 0;
		for (int i = 0; i < bins.Size(); i++) { seen += bins[i]; if (seen > want) return i * 0.05 + 0.025; }
		return -1;
	}

	override void WorldTick()
	{
		let p = players[consoleplayer].mo;
		if (!p) return;
		if (level.time > 70 && level.time <= 420) p.angle += 4;
		if (level.time > 420 && level.time < 770) { p.angle += 0.5; p.vel.xy = (cos(p.angle), sin(p.angle)) * 8; }
	}
}
