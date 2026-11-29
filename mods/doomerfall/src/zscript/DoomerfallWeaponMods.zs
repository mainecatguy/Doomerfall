// DRLA weapon mod packs in dungeons (card weaponmods 01). Owner (2026-11-27): mod packs appear only where guns can, about
// 1/25 as often as guns, and a rare (exotic) pack about 1/3 as often as a basic one. Daggerfall prices them and runs the
// shop side (DoomerfallWeaponMods.cs, with the same numbers).
//
// In a dungeon, guns come from monster drops, so mod packs ride on them: each Doom gun dropped by a fixed loot roll (a
// monster Daggerfall placed; its drop has the engine's fixed loot seed, DD_LootSeed) has a 1 in 25 chance to bring a mod
// pack with it. The roll is a hash of the gun drop's own seed with its own salt, so the same kill gives the same pack in
// every game and no random stream moves: the monster's own drops are exactly as before, and the pack is added beside the
// gun, never in place of anything. The pack is exotic 1 time in 4; half the time it is the map's own favourite kind of
// that rarity (a fixed lean from the map name, so a place's packs recur), else any of the four.
//
// Inactive without a fixed loot seed (stock maps, summoned or revived monsters, guns Daggerfall drops from the inventory,
// guns the location record restores) and without DRLA (no mod pack classes).
class DoomerfallWeaponMods : StaticEventHandler
{
	const PerGun = 1.0 / 25;
	const ExoticShare = 0.25;
	const FavouriteShare = 0.5;
	const Salt = 0x4d6f6473; // "Mods"
	const DeathWindow = 175;  // a gun drop counts only this soon after a seeded monster died (5 seconds)

	int lastSeededDeath;
	Array<Inventory> pending;
	Array<int> rolled; // gun drop seeds already rolled on this map (a replaced drop keeps its seed: the Light Carbine)

	override void WorldLoaded(WorldEvent e)
	{
		lastSeededDeath = -DeathWindow - 1;
		pending.Clear();
		rolled.Clear();
	}

	override void WorldThingDied(WorldEvent e)
	{
		let mo = e.Thing;
		if (mo && mo.bISMONSTER && !mo.player && mo.DD_LootSeed() != 0) lastSeededDeath = level.maptime;
	}

	static bool IsGunPickup(Actor a)
	{
		for (class<Object> c = a.GetClass(); c != null; c = c.GetParentClass())
		{
			name n = c.GetClassName();
			if (n == 'Weapon' || n == 'RLBaseWeaponPickup') return true;
			if (n == 'Inventory') return false;
		}
		return false;
	}

	override void WorldThingSpawned(WorldEvent e)
	{
		let inv = Inventory(e.Thing);
		if (inv == null || level.maptime - lastSeededDeath > DeathWindow || inv.DD_LootSeed() == 0) return;
		if (!DoomerfallAmmoTiers.WasDropped(inv) || !IsGunPickup(inv)) return;
		pending.Push(inv); // judged next tic, once it is clear nobody owns it
	}

	override void WorldTick()
	{
		for (int i = 0; i < pending.Size(); i++)
		{
			let gun = pending[i];
			if (gun == null || gun.Owner != null) continue;
			int seed = gun.DD_LootSeed();
			if (seed == 0 || rolled.Find(seed) != rolled.Size()) continue;
			rolled.Push(seed);
			Roll(gun, seed);
		}
		pending.Clear();
	}

	void Roll(Inventory gun, int lootSeed)
	{
		int seed = DoomerfallAmmoTiers.Mix(DoomerfallAmmoTiers.Mix(0x011c9dc5, lootSeed), Salt);
		double roll = DoomerfallAmmoTiers.Unit(seed, 1);
		static const String BasicPacks[] = { "RLPowerModItem", "RLBulkModItem", "RLAgilityModItem", "RLTechnicalModItem" };
		static const String ExoticPacks[] = { "RLFirestormModItem", "RLSniperModItem", "RLNanoModItem", "RLOnyxModItem" };
		String pack = "";
		if (roll < PerGun)
		{
			bool exotic = DoomerfallAmmoTiers.Unit(seed, 2) < ExoticShare;
			int index = int(DoomerfallAmmoTiers.Unit(seed, 4) * 4);
			if (DoomerfallAmmoTiers.Unit(seed, 3) < FavouriteShare) index = Favourite(exotic);
			index = clamp(index, 0, 3);
			if (exotic) pack = ExoticPacks[index];
			else pack = BasicPacks[index];
		}
		class<Actor> cls = pack;
		DDLog.Debug(String.Format("DFMODS gun %s seed %d roll %.4f -> %s", gun.GetClassName(), lootSeed, roll, pack == "" ? "none" : pack));
		if (pack == "" || cls == null) return;
		let p = Actor.Spawn(cls, gun.pos + (0, 0, 8), NO_REPLACE);
		if (!p) return;
		double angle = DoomerfallAmmoTiers.Unit(seed, 5) * 360;
		p.vel = (cos(angle) * 2, sin(angle) * 2, 4);
		DDLog.Debug(String.Format("DFMODS mod %s beside %s at %.0f %.0f", pack, gun.GetClassName(), gun.pos.x, gun.pos.y));
	}

	// Daggerfall used a mod pack from a hotkey or its inventory (card modpackuse 01; dd_items.cpp UseFromDaggerfall).
	// DRLA's pack asks "use again" on the first use and fits on the second. Daggerfall's Use is already the player's
	// choice, so this gives the pack, sets DRLA's own "asked" token and uses it once: DRLA's second use, with its own
	// rules, sounds and refusal messages. A refused pack is taken back, and Daggerfall keeps its record.
	// Packs already waiting in Doom's inventory are left as they were and keep DRLA's two uses.
	// Returns 0 for anything that is not a mod pack (it is applied as a pickup), 1 used, 2 refused (the player was told).
	static int UseNow(PlayerPawn mo, class<Actor> cls)
	{
		class<Inventory> packClass = (class<Inventory>)(cls);
		if (!mo || !mo.player || !packClass) return 0;
		String n = packClass.GetClassName();
		if (n != "RLPowerModItem" && n != "RLBulkModItem" && n != "RLAgilityModItem" && n != "RLTechnicalModItem"
			&& n != "RLFirestormModItem" && n != "RLSniperModItem" && n != "RLNanoModItem" && n != "RLOnyxModItem") return 0;
		String tag = GetDefaultByType(packClass).GetTag();
		bool armorPack = n == "RLOnyxModItem"; // DRLA's Onyx pack mods worn armor, never a gun.
		bool onArmor = armorPack || Count(mo, "RLCyberneticArmorModdingConfirm") > 0; // DRLA's armor modding is open.

		Weapon gun = mo.player.ReadyWeapon;
		String why = "";
		if (mo.player.cheats & CF_TOTALLYFROZEN) why = "You cannot use that now.";
		else if (armorPack && !WearsDoomArmor(mo)) why = "You are wearing no Doom armor for it.";
		else if (!onArmor && mo.player.PendingWeapon != WP_NOCHANGE) why = "Your weapon is not raised yet.";
		else if (!onArmor && (!gun || gun.GetClassName() == "Fist" || Count(mo, "RLFistSelected") > 0)) why = "You have no gun in your hands.";
		if (why != "") return Refuse(tag, why);

		// Picking a pack up takes a point of DRLA's limit on carried packs and fitting it gives the point back. This pack
		// is never carried, so the limit ends where it started, and a full one does not stop the use.
		int carried = Count(mo, "RLModLimit"), scavenged = Count(mo, "RLScavengerModLimit");
		SetCount(mo, "RLModLimit", carried - 1);
		SetCount(mo, "RLScavengerModLimit", scavenged - 1);
		bool used = false;
		int waiting = mo.CountInv(packClass);
		String asked = "RLUse" .. n.Mid(2, n.Length() - 9) .. "Mod";
		mo.GiveInventory(packClass, 1);
		if (mo.CountInv(packClass) > waiting)
		{
			SetCount(mo, asked, 1);
			used = mo.UseInventory(mo.FindInventory(packClass));
			SetCount(mo, asked, 0);
			if (!used) mo.TakeInventory(packClass, 1);
		}
		SetCount(mo, "RLModLimit", carried);
		SetCount(mo, "RLScavengerModLimit", scavenged);
		DDLog.Debug(String.Format("DFMODS use %s on %s: %s", n, gun ? String.Format("%s", gun.GetClassName()) : "nothing", used ? "fitted" : "refused"));
		if (!used) return Refuse(tag, ""); // DRLA has said why.
		// DRLA fits a gun mod with a sound and no words, so say it was not lost. It speaks for itself about armor.
		if (!onArmor) Console.Printf("You fit the %s to your %s.", tag, gun.GetTag());
		return 1;
	}

	static int Refuse(String tag, String why)
	{
		if (why != "") why = why .. " ";
		Console.Printf("%sThe %s stays in your inventory.", why, tag);
		return 2;
	}

	// DRLA's tokens by name: the classes exist only with DRLA.
	static int Count(Actor mo, String name)
	{
		class<Inventory> c = name;
		return c ? mo.CountInv(c) : 0;
	}

	static void SetCount(Actor mo, String name, int amount)
	{
		class<Inventory> c = name;
		if (c) DoomerfallGuns.SetAmount(mo, c, amount);
	}

	static bool WearsDoomArmor(Actor mo)
	{
		static const String Kinds[] = { "Generic", "Green", "Blue", "Red", "BallisticVest", "BulletProofVest", "Duelist",
			"EnergyShieldedVest", "Gothic", "Medical", "Phaseshift", "Cyberwarrior", "RepulsionWaveSuit", "SurvivalMedi" };
		for (int i = 0; i < Kinds.Size(); i++)
			if (Count(mo, "RL" .. Kinds[i] .. "ArmorToken") > 0 || Count(mo, "RL" .. Kinds[i] .. "ArmorUse") > 0) return true;
		return Count(mo, "RLCyberneticArmorModdingConfirm") > 0;
	}

	// The map's own favourite pack of a rarity: a fixed lean from the map name.
	static int Favourite(bool exotic)
	{
		int h = 0x011c9dc5;
		String map = level.MapName;
		for (int i = 0; i < map.Length(); i++) h = DoomerfallAmmoTiers.Mix(h, map.ByteAt(i));
		return int(DoomerfallAmmoTiers.Unit(h, exotic ? 7 : 6) * 4);
	}
}
