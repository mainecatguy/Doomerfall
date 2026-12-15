version "4.10"

// Test only (extraction_check.py): three tics in, where is the player, does the body fit there, and can it walk?
class DDExtractCheck : EventHandler
{
	override void WorldTick()
	{
		if (level.maptime != 3) return;
		let mo = players[0].mo;
		mo.bPickup = false;	// the probes below must not collect items
		Vector3 at = mo.pos;
		FCheckPosition tm;
		bool fits = mo.CheckPosition(at.xy, false, tm);
		bool standing = abs(at.z - tm.floorz) <= 1;
		bool room = tm.ceilingz - at.z >= mo.Height;
		int walk = 0;
		for (int d = 0; d < 8; d++)
		{
			mo.SetOrigin(at, false);
			if (mo.TryMove(at.xy + (cos(d * 45) * 16, sin(d * 45) * 16), true)) walk++;
		}
		mo.SetOrigin(at, false);
		Console.Printf("DDEXTRACTCHECK pos %.1f %.1f %.1f fits %d standing %d room %d walk %d/8 water %d",
			at.x, at.y, at.z, fits, standing, room, walk, mo.waterlevel);
		Console.Printf("DDEXTRACTCHECK DONE");
	}
}
