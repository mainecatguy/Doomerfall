version "4.10"

// Test only (exact_view.py): holds the player at a spot, then times rendered frames and writes them to the log.
// netevent dfxyaw yaw, then netevent dfxat x y z; 60 frames later it times the next 300 frames.
class DFExactView : EventHandler
{
	Vector3 at;
	double yaw;
	bool ready;
	ui int got;
	ui bool done;
	ui double last;
	ui Array<double> times;

	override void NetworkProcess(ConsoleEvent e)
	{
		if (e.Name == "dfxwalk") walk = 1;
		if (e.Name == "dfxyaw") yaw = e.Args[0];
		if (e.Name != "dfxat") return;
		at = (e.Args[0], e.Args[1], e.Args[2]);
		ready = true;
	}

	int walk;

	override void WorldTick()
	{
		// netevent dfxwalk: from the player start, push forward 2 seconds and log where the body is (spawn test).
		if (walk > 0)
		{
			let p = players[0].mo;
			walk++;
			if (walk == 2 || walk == 72) Console.Printf("DFXWALK tic %d pos %.1f %.1f %.1f floorz %.1f ceilingz %.1f", walk, p.pos.x, p.pos.y, p.pos.z, p.floorz, p.ceilingz);
			if (walk > 2 && walk < 72) p.Thrust(4, p.angle);
		}
		if (!ready) return;
		let mo = players[0].mo;
		mo.SetOrigin(at, false);
		mo.vel = (0, 0, 0);
		mo.A_SetAngle(yaw);
		mo.A_SetPitch(0);
		mo.bNOGRAVITY = true;
		mo.bINVULNERABLE = true;
	}

	override void RenderOverlay(RenderEvent e)
	{
		if (!ready || done) return;
		double now = MSTimeF();
		got++;
		if (got > 60) times.Push(now - last);
		last = now;
		if (times.Size() < 300) return;
		double sum = 0;
		for (int i = 0; i < times.Size(); i++) sum += times[i];
		// p95 by selection: count frames slower than each candidate.
		double p95 = 0;
		for (int i = 0; i < times.Size(); i++)
		{
			int slower = 0;
			for (int j = 0; j < times.Size(); j++) if (times[j] > times[i]) slower++;
			if (slower <= times.Size() / 20 && times[i] > p95) p95 = times[i];
		}
		Console.Printf("DFXFRAME frames %d mean_ms %.3f p95_ms %.3f", times.Size(), sum / times.Size(), p95);
		done = true;
	}
}
