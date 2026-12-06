version "4.14"

// Doom items held by Daggerfall, on the real dungeon. Takes real DRLA items with the real Use check, lets
// Daggerfall's test mode use the blur sphere from its inventory, then makes a synchronized autosave. After the
// save is loaded, it checks that Doom still holds the gun.
class DIHarness : EventHandler
{
	static const double DOORDATA[] = { @DOOR@ };
	static const String USE[] = { @USE@ };
	const LIMIT = 35 * 20;
	const LOADRUN = @LOADRUN@; // The load run takes nothing. It waits for the bridge to load the take run's autosave.

	int phase, timer, index, step, passed, failed;
	bool done;
	Actor item;
	vector3 home;
	vector2 ahead;

	// Loading a save restores this handler's fields from the save (phase 3), so in the load run reaching phase 3
	// means the load happened. WorldLoaded is not used: the restored fields replace whatever it set.
	void AfterLoad()
	{
		phase = 10;
		timer = 0;
		done = false;
		passed = failed = 0;
	}

	void Finish()
	{
		Console.Printf("DIRESULT passed=%d failed=%d", passed, failed);
		Console.Printf("DIDONE %s", failed == 0 ? "passed" : "failed");
		done = true;
	}

	void Report(bool ok, String what)
	{
		if (ok) passed++; else failed++;
		Console.Printf("DICASE %s %s", ok ? "pass" : "FAIL", what);
	}

	void PressUse(PlayerPawn p)
	{
		uint saved = players[0].cmd.buttons;
		players[0].cmd.buttons |= BT_USE;
		players[0].usedown = false;
		p.CheckUse();
		players[0].cmd.buttons = saved;
	}

	void FindClearSpot(PlayerPawn p)
	{
		home = p.pos;
		for (int a = 0; a < 360; a += 45)
		{
			FLineTraceData t;
			if (!p.LineTrace(a, 96, 0, TRF_THRUACTORS, 16, 0, 0, t) || t.HitType == TRACE_HitNone)
			{
				p.angle = a;
				break;
			}
		}
		ahead = (cos(p.angle), sin(p.angle));
		p.pitch = 0;
	}

	void GoHome(PlayerPawn p)
	{
		p.SetOrigin(home, false);
		p.vel = (0, 0, 0);
		p.angle = atan2(ahead.y, ahead.x);
		p.pitch = 0;
	}

	bool AnyPile()
	{
		let it = ThinkerIterator.Create("DoomerfallWorldItem");
		return it.Next() != null;
	}

	void RemoveMonsters()
	{
		Actor mo;
		let it = ThinkerIterator.Create("Actor");
		while (mo = Actor(it.Next()))
			if (mo.bISMONSTER && !mo.player) mo.Destroy();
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
		// Kept outside the switch: a constant-false "if (LOADRUN) break;" inside a case hung UZDoom's script VM.
		if (LOADRUN && phase == 3) AfterLoad();
		if (LOADRUN && phase < 3) return;

		switch (phase)
		{
		case 0: // Enter the dungeon by the test door hook.
			if (inside) { phase = 1; timer = 0; break; }
			if (level.maptime < 8 || CVar.FindCVar("dd_sync_df_phase").GetInt() != 3) break;
			p.SetOrigin((door.xy + normal * 48, door.z), false);
			p.vel = (0, 0, 0);
			p.angle = atan2(-normal.y, -normal.x);
			if (timer < 12) break;
			CVar.FindCVar("dd_tm_use").SetInt(1);
			phase = 1;
			timer = 0;
			break;
		case 1: // Daggerfall's pile list shows it is ready in this space.
			if (timer > LIMIT) { Report(false, "Daggerfall never listed this space"); Finish(); break; }
			if (!inside || !AnyPile() || timer < 35) break;
			RemoveMonsters();
			FindClearSpot(p);
			phase = 2;
			timer = 0;
			break;
		case 2: TakeCase(p); break;
		case 3: // Daggerfall's test mode uses the blur sphere from its inventory. Then save.
			if (timer == 105)
			{
				Report(p.FindInventory("RLShotgun") != null, "Doom holds the RLShotgun it took last (the ready gun)");
				Console.Printf("DISAVE autosave");
				LevelLocals.MakeAutoSave();
			}
			if (timer > 105 + 35 * 8) Finish();
			break;
		case 10: // After the load.
			if (timer < 70) break;
			Report(p.FindInventory("RLShotgun") != null, "Doom holds the RLShotgun after the load");
			Finish();
			break;
		}
	}

	// Entries of USE: "!Name" takes it with the sound system paused when Daggerfall answers (the lost-sound case);
	// "~Name" is health or ammo, which Doom takes by touch while the player walks onto it.
	String ClassOf(String entry)
	{
		return (entry.Left(1) == "!" || entry.Left(1) == "~") ? entry.Mid(1) : entry;
	}

	// Doom's pickup sound for the class: its own PickupSound, and the generic weapon sound for a gun Daggerfall holds.
	Sound ExpectedSound(class<Actor> cls)
	{
		String n = cls.GetClassName();
		if (n == "RLPistolPickup" || n == "RLShotgunPickup") return "misc/w_pkup";
		return Inventory(GetDefaultByType(cls)).PickupSound;
	}

	void CheckSound(PlayerPawn p, class<Actor> cls, String entry)
	{
		Report(p.IsActorPlayingSound(CHAN_ITEM, ExpectedSound(cls)), String.Format("%s: the pickup sound is playing", entry));
	}

	void TakeCase(PlayerPawn p)
	{
		if (index >= USE.Size()) { phase = 3; timer = 0; return; }
		String entry = USE[index];
		bool pauseSound = entry.Left(1) == "!";
		bool touch = entry.Left(1) == "~";
		class<Actor> cls = ClassOf(entry);
		switch (step)
		{
		case 0:
		{
			if (!cls) { Report(false, "missing class " .. entry); index++; return; }
			GoHome(p);
			if (touch) { p.health = 50; players[0].health = 50; }
			item = Actor.Spawn(cls, (home.xy + ahead * (touch ? 40 : 48), home.z), NO_REPLACE);
			timer = 0;
			step = 1;
			break;
		}
		case 1: // DRLA weapons only become pickups after landing.
			if (!item) { Report(false, entry .. " vanished at spawn"); index++; step = 0; break; }
			if (item.bSPECIAL && timer > 8) { GoHome(p); timer = 0; step = 2; break; }
			if (timer > 70) { Report(false, entry .. " never became a pickup"); item.Destroy(); index++; step = 0; }
			break;
		case 2: // One real Use press. Daggerfall answers, and only then does the item leave the floor.
			if (touch)
			{
				// Doom takes it as the player walks onto it. A Use press must not take it.
				if (timer == 3) PressUse(p);
				if (timer == 6) Report(item != null && item.bSPECIAL, entry .. " stays on the floor for a Use press (touch item)");
				if (timer >= 8) p.vel = (ahead * 12, 0);
				if (timer >= 8 && (!item || !item.bSPECIAL))
				{
					Report(true, entry .. " taken by touch");
					step = 3;
				}
				else if (timer > 60) { Report(false, entry .. " never taken by touch"); if (item) item.Destroy(); index++; step = 0; }
				break;
			}
			
			if (timer == 3)
			{
				PressUse(p);
				// P_Ticker resumes sound at the start of every tic; the answer is a net event of the next tic, which runs before that.
				if (pauseSound) S_PauseSound(false, false);
			}
			if (timer < 4) break;
			if (!item || !item.bSPECIAL)
			{
				Report(true, String.Format("%s left the floor after Daggerfall answered (%d tics)", entry, timer - 3));
				CheckSound(p, cls, entry);
				if (pauseSound) S_ResumeSound(false);
				index++;
				step = 0;
			}
			else if (timer > 105)
			{
				Report(false, entry .. " still on the floor");
				if (pauseSound) S_ResumeSound(false);
				item.Destroy();
				index++;
				step = 0;
			}
			break;
		case 3: // After a touch pickup: the sound Doom's own pickup started.
			CheckSound(p, cls, entry);
			p.vel = (0, 0, 0);
			index++;
			step = 0;
			break;
		}
	}
}
