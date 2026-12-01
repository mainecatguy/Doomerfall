version "4.14"

// Skills rise when earned (skillsnow.py run): 10 s of map time after Doom's console loads the save, every 4 seconds for
// 20 seconds it spawns two Barons of Hell in front of the player and, a second later, hurts every living monster near
// the player for far more than its health, as the player with the held gun (DoomerfallSkillXp counts a hit with no puff
// for the ready weapon's skill), so Doom reports that gun skill's uses to Daggerfall as in play.
class SNHarness : StaticEventHandler // static: a loaded save restores only the level handlers it holds
{
	int ready, loadedAt, worlds;
	bool done;

	override void OnRegister() { Console.Printf("SNREGISTERED"); }

	// The title map reports no WorldLoaded here, so the save Doom's console loads is the first world. Runs once, on that one.
	override void WorldLoaded(WorldEvent e) { ready = 0; worlds++; loadedAt = level.maptime; Console.Printf("SNWORLD %d save %d", worlds, e.IsSaveGame); }

	override void WorldTick()
	{
		if (done || worlds < 1 || !playeringame[0] || !players[0].mo) return;
		let p = players[0].mo;
		players[0].cheats |= CF_GODMODE;
		if (!ready && level.maptime >= loadedAt + 350)
		{
			ready = level.maptime;
			let w = players[0].ReadyWeapon;
			Console.Printf("SNREADY at %d, weapon %s", ready, w ? w.GetClassName() : 'none');
		}
		if (!ready) return;
		int t = level.maptime - ready;
		if (t == 35 * 22) { Console.Printf("SNHARNESSDONE"); done = true; }
		if (t < 35 * 2 || t > 35 * 20) return;
		if (t % (35 * 4) == 0)
		{
			for (int i = 0; i < 2; i++)
			{
				let mo = Actor.Spawn('BaronOfHell', p.Vec3Angle(160 + 80 * i, p.angle + 20 * i), ALLOW_REPLACE);
				if (mo) Console.Printf("SNSPAWN %s health %d", mo.GetClassName(), mo.health);
			}
		}
		if (t % (35 * 4) == 35)
		{
			Actor mo;
			let it = ThinkerIterator.Create("Actor");
			while (mo = Actor(it.Next()))
			{
				if (!mo.bIsMonster || mo.health <= 0 || mo.bFriendly || mo.Distance2D(p) > 700) continue;
				int h = mo.health;
				int taken = mo.DamageMobj(p, p, 100000, 'None');
				Console.Printf("SNHIT %s health %d, took %d", mo.GetClassName(), h, taken);
			}
		}
	}
}
