version "4.10"

// Test only (start_check.py): two tics after the map starts, is the player standing on a floor in open air with room for
// the body, and can it walk? Runs after DFStartPlace (door_objects.zs), so it tests what the player gets.
class DFStartCheck : EventHandler
{
	Vector3 spawned;

	override void WorldLoaded(WorldEvent e) { spawned = players[0].mo.pos; }	// after DFStartPlace (handler order)

	// A door entry (dd_treadmill.cpp FinishHandoff) keeps the spawn spot and drops the player onto the floor found
	// below its height (FFCF_ONLYSPAWNPOS). Does the body fit after that?
	static bool DoorPath(Actor mo, Vector3 from)
	{
		mo.SetOrigin(from, false);
		mo.FindFloorCeiling(FFCF_ONLYSPAWNPOS);
		mo.SetZ(mo.floorz);
		FCheckPosition tm;
		return mo.CheckPosition(mo.pos.xy, false, tm) && abs(mo.pos.z - tm.floorz) <= 1 && tm.ceilingz - mo.pos.z >= mo.Height;
	}

	override void WorldTick()
	{
		if (level.maptime != 2) return;
		let mo = players[0].mo;
		mo.bPickup = false;	// the probes below must not collect items
		Vector3 at = mo.pos;
		bool door = DoorPath(mo, spawned);
		mo.SetOrigin(at, false);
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
		bool ok = fits && standing && room && walk > 0;
		Console.Printf("DFSTARTCHECK %s pos %.1f %.1f %.1f floorz %.1f ceilz %.1f fits %d standing %d room %d walk %d/8 spawnz %.1f doorpath %d",
			ok && door ? "PASS" : "FAIL", at.x, at.y, at.z, tm.floorz, tm.ceilingz, fits, standing, room, walk, spawned.z, door);
		Console.Printf("DFSTARTCHECK DONE");
	}
}
