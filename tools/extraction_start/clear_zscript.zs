version "4.10"

// Test only (clear_check.py, card extractionstart 01). WorldLoaded spawns dormant Zombiemen at the spots listed in the
// DDCLRSPN lump ("x y z" lines, written by clear_check.py). On the tic the player is moved ("arrival") it counts the
// living monsters within 10 feet of the player (measured here, apart from the mod: across to the monster's side, and
// the gap between the two bodies up and down). At CheckTic (after the start spot's wait and its kill window) it
// reports where the player is, whether the body fits there, the same count again, and how many test monsters are dead.
class DDClearCheck : EventHandler
{
	const CheckTic = 45;
	const Radius = 10 * 0.3048 * 30;	// 10 feet at 30 map units per metre
	Array<Actor> spawned;
	Vector3 last;
	int arrivalNear, arrivalTic;

	override void WorldLoaded(WorldEvent e)
	{
		int lump = Wads.CheckNumForName("DDCLRSPN", Wads.ns_global);
		if (lump < 0) return;
		Array<String> lines, f;
		Wads.ReadLump(lump).Split(lines, "\n", TOK_SKIPEMPTY);
		for (int i = 0; i < lines.Size(); i++)
		{
			f.Clear();
			lines[i].Split(f, " ", TOK_SKIPEMPTY);
			if (f.Size() < 3) continue;
			let a = Actor.Spawn("ZombieMan", (f[0].ToDouble(), f[1].ToDouble(), f[2].ToDouble()), NO_REPLACE);
			if (!a) continue;
			a.bDormant = true;
			spawned.Push(a);
		}
		Console.Printf("DDCLEARCHECK spawned %d", spawned.Size());
		arrivalNear = arrivalTic = -1;
		last = players[0].mo.pos;
	}

	int CountNear(Actor mo, bool show)
	{
		int near = 0;
		let it = ThinkerIterator.Create("Actor");
		Actor a;
		while (a = Actor(it.Next()))
		{
			if (!a.bIsMonster || a.health <= 0 || a.player) continue;
			double across = (a.pos.xy - mo.pos.xy).Length() - a.radius;
			double gap = max(a.pos.z - (mo.pos.z + mo.Height), mo.pos.z - (a.pos.z + a.height));
			if (across > Radius || gap > Radius) continue;
			near++;
			if (show) Console.Printf("DDCLEARCHECK near %s at %.1f %.1f %.1f, spawned at %.1f %.1f %.1f", a.GetClassName(), a.pos.x, a.pos.y, a.pos.z,
				a.SpawnPoint.x, a.SpawnPoint.y, a.SpawnPoint.z);
		}
		return near;
	}

	override void WorldTick()
	{
		let mo = players[0].mo;
		if (arrivalTic < 0 && (mo.pos - last).Length() > 32)
		{
			arrivalTic = level.maptime;
			arrivalNear = CountNear(mo, true);
		}
		last = mo.pos;
		if (level.maptime != CheckTic) return;
		mo.bPickup = false;
		Vector3 at = mo.pos;
		FCheckPosition tm;
		bool fits = mo.CheckPosition(at.xy, false, tm);
		bool standing = abs(at.z - tm.floorz) <= 1;
		bool room = tm.ceilingz - at.z >= mo.Height;
		int living = 0;
		let it = ThinkerIterator.Create("Actor");
		Actor a;
		while (a = Actor(it.Next())) if (a.bIsMonster && a.health > 0 && !a.player) living++;
		int dead = 0;
		for (int i = 0; i < spawned.Size(); i++) if (!spawned[i] || spawned[i].health <= 0) dead++;
		Console.Printf("DDCLEARCHECK pos %.1f %.1f %.1f fits %d standing %d room %d near %d living %d dead %d of %d arrival tic %d near %d",
			at.x, at.y, at.z, fits, standing, room, CountNear(mo, false), living, dead, spawned.Size(), arrivalTic, arrivalNear);
		Console.Printf("DDCLEARCHECK DONE");
	}
}
