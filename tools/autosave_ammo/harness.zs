version "4.14"

// Map-change autosave and ammo tiers (autosave_ammo.py). Mode "save": walks from town into Privateer's Hold by its door,
// so the arrival autosave is made, and logs the ammo handler's state on every tic the new map runs. Mode "load": after
// the save is loaded, logs how many loose pickups are plain Doom ammo and how many are tiered, for ten seconds, then
// puts the player on one plain pickup and logs what it gave.
class AAHarness : StaticEventHandler
{
	static const double DOORDATA[] = { @DOOR@ };
	const MODE = "@MODE@";

	int phase, timer;
	bool done;
	Inventory touched;
	int before[4];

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
		Console.Printf("AASTATE %s map=%s maptime=%d gametic=%d areaLevel=%d rules=%d pending=%d plain=%d tiered=%d",
			when, level.MapName, level.maptime, gametic, h.areaLevel, h.rules, h.pending.Size(), plain, tiered);
	}

	Inventory FirstPlain()
	{
		let it = ThinkerIterator.Create("Inventory");
		Inventory inv;
		while (inv = Inventory(it.Next()))
			if (!inv.Owner && !(inv is "DoomerfallAmmoPickup") && DoomerfallAmmoTiers.PlainType(inv) >= 0) return inv;
		return null;
	}

	void Reserves(out int a, out int b, out int c, out int d)
	{
		let p = players[0].mo;
		a = p.CountInv("Clip"); b = p.CountInv("Shell"); c = p.CountInv("RocketAmmo"); d = p.CountInv("Cell");
	}

	override void WorldLoaded(WorldEvent e)
	{
		if (MODE == "save" && phase == 1) Note("loaded");
		if (MODE == "load" && e.IsSaveGame) { phase = 1; timer = 0; Note("after-load"); }
	}

	override void WorldTick()
	{
		if (done || !playeringame[0] || !players[0].mo) return;
		let p = players[0].mo;
		p.bNOTARGET = true;
		players[0].cheats |= CF_GODMODE;
		bool inside = level.MapName ~== "MAP01";
		timer++;
		if (timer > 35 * 60) { Console.Printf("AADONE timed out in phase %d", phase); done = true; return; }
		if (MODE == "load")
		{
			if (phase == 0) return;
			if (phase == 1)
			{
				if (timer <= 5 || timer % 35 == 0) Note("loaded-tick");
				if (timer >= 350) { phase = 2; timer = 0; }
				return;
			}
			if (phase == 2)
			{
				touched = FirstPlain();
				if (!touched) { Console.Printf("AADONE no plain pickup left"); done = true; return; }
				int a, b, c, d;
				Reserves(a, b, c, d);
				Console.Printf("AATOUCH %s amount %d at %.0f %.0f; Doom reserves before: clip %d shell %d rocket %d cell %d",
					touched.GetClassName(), touched.Amount, touched.pos.x, touched.pos.y, a, b, c, d);
				p.SetOrigin(touched.pos, false);
				p.vel = (0, 0, 0);
				touched.Touch(p); // What P_TouchSpecialThing calls when the player walks onto it.
				phase = 3; timer = 0;
				return;
			}
			if (timer == 35)
			{
				int a, b, c, d;
				Reserves(a, b, c, d);
				Console.Printf("AATOUCH after: pickup %s; Doom reserves: clip %d shell %d rocket %d cell %d",
					touched ? "still there" : "taken", a, b, c, d);
				Note("end");
				Console.Printf("AADONE ok");
				done = true;
			}
			return;
		}
		switch (phase)
		{
		case 0: // Outdoors in town, once Daggerfall is in play and has answered the town's level.
			if (inside || level.maptime < 70 || CVar.FindCVar("dd_sync_df_phase").GetInt() != 3 || DoomerfallAmmoTiers.Get().areaLevel < 0) break;
			Note("town");
			phase = 1; timer = 0;
			break;
		case 1: // Stand at the dungeon door and press Use until the dungeon loads.
			if (inside) { phase = 2; timer = 0; Note("first-tick"); break; }
			{
				vector3 door = (DOORDATA[0], DOORDATA[1], DOORDATA[2]);
				vector2 normal = (DOORDATA[3], DOORDATA[4]);
				p.SetOrigin((door.xy + normal * 48, door.z), false);
				p.vel = (0, 0, 0);
				p.angle = atan2(-normal.y, -normal.x);
				if (timer == 31 || timer % 140 == 139) CVar.FindCVar("dd_tm_use").SetInt(1);
			}
			break;
		case 2: // Inside: every tic the playsim runs, until things settle.
			if (timer <= 12 || timer % 35 == 0) Note("inside");
			if (timer >= 140) { Console.Printf("AADONE ok"); done = true; }
			break;
		}
	}
}
