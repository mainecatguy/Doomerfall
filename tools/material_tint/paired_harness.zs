version "4.14"

// Material tint, paired run (tools/material_tint/paired.py). In town: spawns a row of DRLA guns in view, so Doom asks
// Daggerfall each one's material and draws it once tinted. The Python side reads Doom's log and names the guns to take
// (netevent mt_take:<i>, then mt_go). The harness takes them with Use, presses every hotkey, walks into the dungeon by
// the test door (an area change), presses every hotkey again and says MTSAVE. Python then saves, loads and presses the
// hotkeys once more through the console. Static, so it lives on through the map change.
class MTHarness : StaticEventHandler
{
	static const double DOORDATA[] = { @DOOR@ };
	static const String GUNS[] = { "RLPistolPickup", "RLShotgunPickup", "RLCombatShotgunPickup", "RLChaingunPickup",
		"RLPlasmaRiflePickup", "RLRocketLauncherPickup", "RLBFG9000Pickup", "RLStormUziPickup", "RLLaserRiflePickup",
		"RLMinigunPickup", "RLUziPickup", "RLBattleRiflePickup", "RLDoubleShotgunPickup", "RLSuperShotgunPickup" };
	const LIMIT = 35 * 30;

	int phase, timer, step, takeAt, key;
	bool done, go;
	Array<int> takes;
	Array<Actor> items;
	vector3 home;
	vector2 ahead;

	void Next() { phase++; timer = 0; step = 0; }

	void PressUse(PlayerPawn p)
	{
		uint saved = players[0].cmd.buttons;
		players[0].cmd.buttons |= BT_USE;
		players[0].usedown = false;
		p.CheckUse();
		players[0].cmd.buttons = saved;
	}

	override void NetworkProcess(ConsoleEvent e)
	{
		if (e.Name.Left(8) == "mt_take:") takes.Push(e.Name.Mid(8).ToInt());
		else if (e.Name == "mt_go") go = true;
	}

	// Presses hotkeys 1 to 9, one every 50 tics, through the engine's hotkey path. True when all are pressed.
	bool PressKeys()
	{
		if (timer % 50 != 1) return false;
		if (key >= 9) { key = 0; return true; }
		key++;
		Console.Printf("MTKEY %d", key);
		EventHandler.SendNetworkEvent(String.Format("dd_hotkey:%d:0", key));
		return false;
	}

	override void WorldTick()
	{
		if (done || !playeringame[0] || !players[0].mo) return;
		let p = players[0].mo;
		p.bNOTARGET = true;
		players[0].cheats |= CF_GODMODE;
		bool inside = level.MapName.Left(3) ~== "DDS" || level.MapName ~== "MAP01";
		vector3 door = (DOORDATA[0], DOORDATA[1], DOORDATA[2]);
		vector2 normal = (DOORDATA[3], DOORDATA[4]);
		timer++;
		switch (phase)
		{
		case 0: // Town ready.
			if (level.maptime < 35 || CVar.FindCVar("dd_sync_df_phase").GetInt() != 3) break;
			home = p.pos;
			ahead = (cos(p.angle), sin(p.angle));
			p.pitch = 0;
			Next();
			break;
		case 1: // A fan of guns 160 units ahead, all in view.
			for (int i = 0; i < GUNS.Size(); i++)
			{
				double a = p.angle - 35 + 70.0 * i / (GUNS.Size() - 1);
				Actor mo = Actor.Spawn(GUNS[i], (home.xy + (cos(a), sin(a)) * 160, home.z), ALLOW_REPLACE);
				items.Push(mo);
				Console.Printf("MTSPAWN %d %s", i, mo ? mo.GetClassName() : 'none');
			}
			Next();
			break;
		case 2: // Python names the guns to take.
			if (timer > LIMIT) { Console.Printf("MTDONE no takes named"); done = true; break; }
			if (go) Next();
			break;
		case 3: // Take each named gun with Use, standing just short of it.
			if (takeAt >= takes.Size()) { Next(); break; }
			if (step == 0)
			{
				Actor mo = takes[takeAt] < items.Size() ? items[takes[takeAt]] : null;
				if (!mo) { Console.Printf("MTFAIL gun %d is gone", takes[takeAt]); takeAt++; break; }
				vector2 d = (mo.pos.xy - home.xy).Unit();
				p.SetOrigin((mo.pos.xy - d * 40, home.z), false);
				p.vel = (0, 0, 0);
				p.angle = atan2(d.y, d.x);
				p.pitch = 10;
				timer = 0;
				step = 1;
			}
			else if (timer == 5) PressUse(p);
			else if (timer >= 80) { Console.Printf("MTTOOK %d", takes[takeAt]); takeAt++; step = 0; }
			break;
		case 4: // Draw every hotkey's gun.
			items.Clear();
			if (PressKeys()) { Console.Printf("MTAREA"); Next(); }
			break;
		case 5: // Into the dungeon by the test door hook.
			if (inside) { Next(); break; }
			p.SetOrigin((door.xy + normal * 48, door.z), false);
			p.vel = (0, 0, 0);
			p.angle = atan2(-normal.y, -normal.x);
			if (timer == 12) CVar.FindCVar("dd_tm_use").SetInt(1);
			if (timer > LIMIT) { Console.Printf("MTDONE never got inside"); done = true; }
			break;
		case 6:
			if (timer < 35 * 4) break;
			Console.Printf("MTINSIDE");
			Next();
			break;
		case 7:
			if (PressKeys()) { Console.Printf("MTSAVE"); done = true; }
			break;
		}
	}
}
