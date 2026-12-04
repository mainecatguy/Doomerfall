version "4.14"

// Ammo tier level across a map change (ammo_level_change.py). In town, makes Doom's last received area level 30 (what a
// level 30 town leaves behind), enters by the test door, and logs the ammo handler's state on every tic the new map
// runs: whether any pickup is rolled while that stale level is still there.
class ALHarness : StaticEventHandler
{
	static const double DOORDATA[] = { @DOOR@ };
	const STALE = 30;

	int phase, timer, logged;
	bool done;

	void Note(String when)
	{
		let h = DoomerfallAmmoTiers.Get();
		int plain = 0, tiered = 0;
		let it = ThinkerIterator.Create("Inventory");
		Inventory inv;
		while (inv = Inventory(it.Next()))
		{
			if (inv.Owner) continue;
			if (inv is "DoomerfallAmmoPickup") tiered++;
			else if (DoomerfallAmmoTiers.PlainType(inv) >= 0) plain++;
		}
		Console.Printf("ALSTATE %s map=%s maptime=%d gametic=%d areaLevel=%d rules=%d pending=%d plain=%d tiered=%d",
			when, level.MapName, level.maptime, gametic, h.areaLevel, h.rules, h.pending.Size(), plain, tiered);
	}

	override void WorldLoaded(WorldEvent e) { logged = 0; if (phase == 1) Note("loaded"); }

	override void WorldTick()
	{
		if (done || !playeringame[0] || !players[0].mo) return;
		let p = players[0].mo;
		p.bNOTARGET = true;
		players[0].cheats |= CF_GODMODE;
		bool inside = level.MapName.Left(3) ~== "DDS" || level.MapName ~== "MAP01";
		timer++;
		if (timer > 35 * 40) { Console.Printf("ALDONE timed out in phase %d", phase); done = true; return; }
		switch (phase)
		{
		case 0: // Outdoors in town, once Daggerfall is in play and has answered the town's level.
			if (inside || level.maptime < 70 || CVar.FindCVar("dd_sync_df_phase").GetInt() != 3 || DoomerfallAmmoTiers.Get().areaLevel < 0) break;
			Note("town");
			phase = 1; timer = 0;
			break;
		case 1: // Stand at the door, set the stale level, press Use until the space loads.
			if (inside) { phase = 2; timer = 0; Note("first-tick"); break; }
			{
				vector3 door = (DOORDATA[0], DOORDATA[1], DOORDATA[2]);
				vector2 normal = (DOORDATA[3], DOORDATA[4]);
				p.SetOrigin((door.xy + normal * 48, door.z), false);
				p.vel = (0, 0, 0);
				p.angle = atan2(-normal.y, -normal.x);
				if (timer == 20) EventHandler.SendNetworkEvent("dfa_level:" .. STALE);
				if (timer == 30) Note("before-use");
				if (timer == 31 || timer % 140 == 139) CVar.FindCVar("dd_tm_use").SetInt(1);
			}
			break;
		case 2: // Inside: every tic the playsim runs, until things settle.
			if (timer <= 12 || timer % 35 == 0) Note("inside");
			if (timer >= 140) { Console.Printf("ALDONE ok"); done = true; }
			break;
		}
	}
}
