version "4.14"

// One-step mod pack test (tools/weapon_mods/hotkey_use.py). Test only. Daggerfall's -dfmodpacktest puts Power Modpacks on
// hotkey 9. This presses the real hotkeys (dd_hotkey; 8 makes Daggerfall open its inventory) and logs the guns' mods.
// Load run (hk_mode 2): logs the mods the loaded save holds.
class HKUse : StaticEventHandler
{
	int step, wait, loadedAt;
	bool done, loaded;

	static String Mods(PlayerPawn p)
	{
		String s = "";
		for (let i = p.Inv; i; i = i.Inv)
		{
			String n = i.GetClassName();
			if (i.Amount > 0 && !(i is "Weapon") && (n.IndexOf("Mod") >= 0) && n.IndexOf("TypeWeapon") < 0 && n.IndexOf("Armor") < 0)
				s = s .. String.Format(" %s=%d", n, i.Amount);
		}
		return s;
	}

	void Note(String what)
	{
		let p = players[0].mo;
		Console.Printf("HKUSE %s: gun %s:%s", what, players[0].ReadyWeapon ? players[0].ReadyWeapon.GetClassName() : 'none', Mods(p));
	}

	void Raise(String cls)
	{
		let p = players[0].mo;
		class<Inventory> c = cls;
		if (!p.FindInventory(c)) p.GiveInventory(c, 1);
		players[0].PendingWeapon = Weapon(p.FindInventory(c));
	}

	void Key(int k) { EventHandler.SendNetworkEvent(String.Format("dd_hotkey:%d:0", k)); }

	override void WorldLoaded(WorldEvent e)
	{
		if (!e.IsSaveGame) return;
		loaded = true;
		loadedAt = level.maptime;
	}

	override void WorldTick()
	{
		let p = players[0].mo;
		if (done || !p || !players[0].ReadyWeapon) return;
		if (CVar.FindCVar("hk_mode").GetInt() == 2)
		{
			if (!loaded || level.maptime - loadedAt < 140) return;
			Note("after load");
			Console.Printf("HKUSE done");
			done = true;
			return;
		}
		if (step == 0 && level.maptime < 350) return; // Daggerfall gives the packs a few seconds into the game.
		if (wait > 0) { wait--; return; }
		wait = 105;
		switch (step++)
		{
		case 0: Note("start"); Key(1); break;
		case 1: Note("fist raised, pressing 9"); Key(9); break;
		case 2: Note("after press with the fist"); Raise("RLPistol"); break;
		case 3: Note("pistol raised, pressing 9 once"); Key(9); break;
		case 4: Note("after one press"); Key(9); break;
		case 5: Note("after press 2"); Key(9); break;
		case 6: Note("after press 3"); Key(9); break;
		case 7: Note("after press 4"); Key(9); break;
		case 8: Note("after press 5"); Raise("RLChameleonRifle"); break;
		case 9: Note("gun that takes no basic mods, pressing 9"); Key(9); break;
		case 10: Note("after press on it"); Raise("RLShotgun"); p.GiveInventory("RLPowerModItem", 1); break;
		case 11:
			Console.Printf("HKUSE waiting pack: %d carried", p.CountInv("RLPowerModItem"));
			Note("shotgun with a waiting pack, pressing 9"); Key(9); break;
		case 12:
			Console.Printf("HKUSE waiting pack: %d carried", p.CountInv("RLPowerModItem"));
			Note("after press"); p.UseInventory(p.FindInventory("RLPowerModItem")); break;
		case 13: Note("waiting pack used once (DRLA asks)"); p.UseInventory(p.FindInventory("RLPowerModItem")); break;
		case 14:
			Console.Printf("HKUSE waiting pack: %d carried", p.CountInv("RLPowerModItem"));
			Note("waiting pack used twice"); Raise("RLChaingun"); break;
		case 15: Note("chaingun, pressing 8 for the inventory Use"); Key(8); wait = 210; break;
		case 16: break;
		case 17: Note("after the inventory Use"); Raise("RLCombatShotgun"); break;
		case 18: OtherPacks(); Note("combat shotgun after the other packs"); Raise("RLPistol"); break;
		case 19: Note("pistol before save"); Console.Printf("HKUSE asking for an autosave"); Level.MakeAutoSave(); break;
		case 20: Console.Printf("HKUSE done"); done = true; break;
		}
	}

	// The other seven packs, straight through UseNow on fresh guns (the hotkey only holds Power packs).
	void OtherPacks()
	{
		static const String Packs[] = { "RLBulkModItem", "RLAgilityModItem", "RLTechnicalModItem", "RLFirestormModItem", "RLSniperModItem", "RLNanoModItem", "RLOnyxModItem" };
		static const String Guns[] = { "RLBattleRifle", "RLPlasmaRifle", "RLRocketLauncher", "RLBFG9000", "RLDoubleShotgun", "RLCombatShotgun", "RLCombatShotgun" };
		let p = players[0].mo;
		Weapon was = players[0].ReadyWeapon;
		for (int i = 0; i < Packs.Size(); i++)
		{
			class<Inventory> gun = Guns[i];
			if (!p.FindInventory(gun)) p.GiveInventory(gun, 1);
			class<Actor> pack = Packs[i];
			// UseNow reads the gun from the ready weapon and its Selected token, as DRLA does, so set both as a raise would.
			String selected = Guns[i] .. "Selected", old = players[0].ReadyWeapon.GetClassName() .. "Selected";
			class<Inventory> sel = selected, oldSel = old;
			if (oldSel) p.TakeInventory(oldSel, 1);
			players[0].ReadyWeapon = Weapon(p.FindInventory(gun));
			p.GiveInventory(sel, 1);
			int before = p.CountInv("RLModLimit");
			int result = DoomerfallWeaponMods.UseNow(p, pack);
			Console.Printf("HKUSE pack %s on %s: result %d, carried %d, limit %d to %d:%s", Packs[i], Guns[i], result,
				p.CountInv((class<Inventory>)(pack)), before, p.CountInv("RLModLimit"), Mods(p));
			p.TakeInventory(sel, 1);
			if (oldSel) p.GiveInventory(oldSel, 1);
			players[0].ReadyWeapon = was;
		}
	}
}
