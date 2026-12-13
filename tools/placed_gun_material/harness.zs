version "4.14"

// Placed gun material (materials 01), paired: after a real New Game, in the Privateer's Hold start dungeon (MAP01 of the
// converted privateershold.wad), list the guns the converter placed (DoomerfallLoot markers), take the one nearest the
// start with a real Use press, so Daggerfall rolls its material through the bridge. Every step prints a PG line.
// Test only, loaded by tools/placed_gun_material/paired.py.
// Modes: 0 fresh (New Game, take), 1 save (New Game, autosave, take), 2 load (load mode 1's autosave, take, autosave
// again), 3 inventory (load mode 2's autosave, wait, autosave again: the taken gun must still be in Daggerfall's save).
class PGHarness : EventHandler // Not static: a bundled load restores phase from the save, which is how a load run resumes.
{
	static int Mode() { return @MODE@; }
	int phase, timer, next, taken;
	bool done, resumed, active;
	String activeName;
	vector3 start;
	Actor gun;
	Array<Actor> guns;

	void Finish(String how) { Console.Printf("PGDONE %s", how); done = true; }

	void PressUse(PlayerPawn p)
	{
		uint saved = players[0].cmd.buttons;
		players[0].cmd.buttons |= BT_USE;
		players[0].usedown = false;
		p.CheckUse();
		players[0].cmd.buttons = saved;
	}

	static bool IsGunPickup(Actor a)
	{
		String n = a.GetClassName();
		return n.Left(2) == "RL" && n.Mid(n.Length() - 6) == "Pickup" && a is "Inventory" && !Inventory(a).Owner && a.bSPECIAL
			&& !(a is "Ammo") && !(a is "Health") && !(a is "Armor") && !(a is "PowerupGiver");
	}

	override void WorldTick()
	{
		if (done) return;
		let p = players[0].mo;
		if (!p) return;
		timer++;
		players[0].cheats |= CF_GODMODE;
		p.bNOTARGET = true;
		level.SetFrozen(phase < 2);	// Monsters stay put until the take, which needs a running level.
		if ((Mode() == 2 || Mode() == 3) && phase < 2) return;	// A load run waits for the bridge to load the autosave.
		if ((Mode() == 2 || Mode() == 3) && !resumed) { resumed = true; timer = 0; Console.Printf("PGRESUMED %s phase %d", level.MapName, phase); }
		switch (phase)
		{
		case 0: // The New Game arrival in the dungeon, with Daggerfall in play.
		{
			if (!(level.MapName ~== "MAP01") || CVar.FindCVar("dd_sync_df_phase").GetInt() != 3) { timer = 0; break; }
			if (timer < 35 * 3) break;
			start = p.pos;
			Console.Printf("PGARRIVED %s at %.0f %.0f %.0f", level.MapName, p.pos.x, p.pos.y, p.pos.z);
			let it = ThinkerIterator.Create("Inventory");
			Actor a;
			while (a = Actor(it.Next()))
			{
				if (!IsGunPickup(a)) continue;
				Console.Printf("PGGUN %s seed %08x spawned at %.0f %.0f %.0f", a.GetClassName(), a.DD_LootSeed(), a.SpawnPoint.x, a.SpawnPoint.y, a.SpawnPoint.z);
				guns.Push(a);
			}
			if (!guns.Size()) { Finish("noplacedgun"); break; }
			phase = 1; timer = 0;
			break;
		}
		case 1: // The save run saves before the take. Every run waits the same time here.
			if (timer < 35) break;
			phase = 2; timer = 0;
			if (Mode() == 1) { Console.Printf("PGSAVE before take"); LevelLocals.MakeAutoSave(); }	// Written after this tic, in phase 2.
			break;
		case 2: // One real Use press in front of each gun in turn. Daggerfall answers, then it leaves the floor.
			if (timer < 35 && (Mode() == 2 || Mode() == 3) && next == 0) break;	// After a load, let the bridge settle.
			if (Mode() == 3) { phase = 4; timer = 0; break; }	// Never here: mode 3 loads a save made in phase 4.
			if (active && (!gun || (timer > 4 && !gun.bSPECIAL))) { Console.Printf("PGTAKEN %s", activeName); gun = null; active = false; taken++; break; }
			if (!active)
			{
				if (next >= guns.Size()) { phase = 3; timer = 0; break; }
				gun = guns[next++];
				timer = 0;
				if (!gun) { Console.Printf("PGMISSING %d", next - 1); break; }
				active = true;
				activeName = gun.GetClassName();
			}
			if (timer == 1 || timer == 35)
			{
				// Loot piles nearby would take the Use press, so the gun is carried to a clear spot by the start, as in
				// tools/fixed_drops. Its id comes from where the map placed it, not from where it lies now.
				p.SetOrigin(start, false);
				p.vel = (0, 0, 0);
				p.pitch = 0;
				for (int a = 0; a < 360; a += 45)
				{
					FLineTraceData t;
					if (!p.LineTrace(a, 96, 0, TRF_THRUACTORS, 16, 0, 0, t) || t.HitType == TRACE_HitNone) { p.angle = a; break; }
				}
				gun.SetOrigin((start.xy + (cos(p.angle), sin(p.angle)) * 48, start.z), false);
				gun.vel = (0, 0, 0);
				Console.Printf("PGTAKE %s seed %08x spawned at %.0f %.0f %.0f", gun.GetClassName(), gun.DD_LootSeed(), gun.SpawnPoint.x, gun.SpawnPoint.y, gun.SpawnPoint.z);
			}
			if (timer == 4 || timer == 38) PressUse(p);
			if (timer > 35 * 4) { Console.Printf("PGLEFT %s", activeName); gun.SetOrigin(gun.SpawnPoint, false); gun = null; active = false; }	// Too heavy, say.
			break;
		case 3: // Daggerfall stores the guns. The load run then saves with them in the inventory.
			if (timer < 35 * 2) break;
			if (!taken) { Finish("nothing taken"); break; }
			phase = 4; timer = 0;
			if (Mode() == 2) { Console.Printf("PGSAVE after take"); LevelLocals.MakeAutoSave(); }	// Written in phase 4.
			break;
		case 4: // The inventory run loaded the save made after the take: save once more, so its Daggerfall save is checked.
			if (Mode() == 3 && timer == 35 * 3) { Console.Printf("PGSAVE after load"); LevelLocals.MakeAutoSave(); }
			if (timer > 35 * 8) Finish("passed");	// Time for the bundled save to be written.
			break;
		}
	}
}
