version "4.14"

// DRLA assembly keeps the gun's material (goal bugfix b9; tools/gun_assembly/assembly.py). Test only.
// Daggerfall's -dfassemblytest puts a Dwarven pistol on hotkey 7 and an Iron shotgun on hotkey 6. This draws the pistol
// with the real hotkey, runs DRLA's own Silenced Pistol assembly on it (its confirm token, then the pistol's
// AssembleSilencedPistol state, as the fire button would after the mod packs), swaps to the shotgun and back, and asks
// for an autosave. Load run (ga_mode 2): logs what the loaded game holds. Each step logs Doom's guns and the held gun's
// material token (DoomerfallGunMaterial, material + 1: Dwarven is 5).
class GAHarness : StaticEventHandler
{
	int step, wait, loadedAt;
	bool done, loaded;

	void Note(String what)
	{
		let p = players[0].mo;
		String guns = "";
		for (let i = p.Inv; i; i = i.Inv)
			if (i is "Weapon" && DoomerfallGuns.PickupFor(Weapon(i)) != "") guns = guns .. " " .. i.GetClassName();
		Console.Printf("GASM %s: ready %s, guns%s, material token %d", what,
			players[0].ReadyWeapon ? players[0].ReadyWeapon.GetClassName() : 'none', guns, p.CountInv("DoomerfallGunMaterial"));
	}

	void Key(int k) { EventHandler.SendNetworkEvent(String.Format("dd_hotkey:%d:0", k)); }

	void Assemble()
	{
		let w = players[0].ReadyWeapon;
		State s = w ? w.FindState("AssembleSilencedPistol") : null;
		if (!w || w.GetClassName() != 'RLPistol' || !s)
		{
			Console.Printf("GASM cannot assemble: ready %s", w ? w.GetClassName() : 'none');
			return;
		}
		players[0].mo.GiveInventory("RLSilencedPistolConfirm", 1);
		players[0].SetPSprite(PSP_WEAPON, s);
	}

	override void WorldLoaded(WorldEvent e)
	{
		if (!e.IsSaveGame) return;
		loaded = true;
		loadedAt = level.maptime;
	}

	override void WorldTick()
	{
		let p = players[0].mo;
		if (done || !p) return;
		if (CVar.FindCVar("ga_mode").GetInt() == 2)
		{
			if (!loaded || level.maptime - loadedAt < 175) return;
			Note("after load");
			Console.Printf("GASM done");
			done = true;
			return;
		}
		if (step == 0 && level.maptime < 350) return; // Daggerfall gives the guns a few seconds into the game.
		if (wait > 0) { wait--; return; }
		wait = 105;
		switch (step++)
		{
		case 0: Note("start, pressing 7"); Key(7); break;
		case 1: Note("pistol drawn, assembling"); Assemble(); break;
		case 2: Note("after assembly, pressing 6"); Key(6); break;
		case 3: Note("shotgun drawn, pressing 7"); Key(7); break;
		case 4: Note("assembled gun drawn again"); Console.Printf("GASM asking for an autosave"); Level.MakeAutoSave(); break;
		case 5: Console.Printf("GASM done"); done = true; break;
		}
	}
}
