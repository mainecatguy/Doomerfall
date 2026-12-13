// Weapon hotkeys. Daggerfall holds every gun the player owns and the hotkey table. Doom holds only the active gun.
// The engine (dd_items.cpp) turns Daggerfall's bridge events into these network events, and this handler's
// "dfg_out:" events back into bridge events. Nothing here runs unless Daggerfall sends a gun event.
//
//   dfg_state:<request>:<amount>:<class>  one state line of the gun the next dfg_equip gives
//   dfg_equip:<request>:<flags>:<pickup>  take every gun and give this one; flags 1 keep the ready gun, 2 give nothing,
//                                         3 raise the held gun, 4 raise the fist (no gun changes hands), 5 set the
//                                         held gun's enchantment lines (DoomerfallGunMagic.zs) and change nothing else
//   dfg_drop:<request>:<flags>:<pickup>   Daggerfall's inventory window dropped this Doom item: spawn its pickup in front
//                                         of the player, carrying the gun's dfg_state lines (flags 0x200: the gun Doom
//                                         holds, whose live state goes instead); answers dfg_out:dropped
//
// A gun's state is its per-class inventory, every item named <Weapon>... (DRLA's RL<Weapon>Clip magazine,
// <Weapon>ModLimit, and its mods). It leaves Doom with the gun and comes back with it, so swapping never reloads.
class DoomerfallGuns : EventHandler
{
	const FlagAdopt = 1;
	const FlagClear = 2;
	const FlagSelect = 3;
	const FlagFist = 4;
	const FlagRefresh = 5; // only the enchantment lines change (DoomerfallGunEnchants.cs; not yet in the bridge header)
	const Taken = 0;   // DFB_ITEM_TAKEN
	const Refused = 4; // DFB_ITEM_REFUSED

	Array<String> stateNames;
	Array<int> stateAmounts;
	int stateRequest;

	// Items leave the player only by Daggerfall's inventory window. Doom's drops are blocked in d_net.cpp, and DRLA's
	// "Drop Item" key (Zoom: guns, the Technician's scrap, mod packs, armor) in g_game.cpp. M's backpack toss ("use
	// RLSpecialItemDropper") fails here: the dropper is kept at 0.
	override void WorldTick()
	{
		static const String dropper[] = { "RLSpecialItemDropper" };
		class<Inventory> c = dropper[0];
		if (c && consoleplayer >= 0 && players[consoleplayer].mo) players[consoleplayer].mo.TakeInventory(c, 999);
	}

	override void NetworkProcess(ConsoleEvent e)
	{
		if (e.Name.Left(4) != "dfg_" || e.Name.Left(8) == "dfg_out:") return;
		Array<String> f;
		e.Name.Split(f, ":");
		let mo = players[e.Player].mo;
		if (f[0] == "dfg_state" && f.Size() >= 4)
		{
			int request = f[1].ToInt();
			if (request != stateRequest) { stateNames.Clear(); stateAmounts.Clear(); stateRequest = request; }
			stateNames.Push(f[3]);
			stateAmounts.Push(f[2].ToInt());
		}
		else if (f[0] == "dfg_equip" && f.Size() >= 4) Equip(mo, f[1].ToInt(), f[2].ToInt(), f[3]);
		else if (f[0] == "dfg_drop" && f.Size() >= 4) Drop(mo, f[1].ToInt(), f[2].ToInt(), f[3]);
		if (f[0] != "dfg_state") DoomerfallGunAssembly.Sync(mo); // the gun Daggerfall's swap left (DoomerfallGunAssembly.zs)
	}

	// A DRLA gun with any mod on it drops as its ...PickupModded class, which shows the mods and hands them over.
	static bool Modded(Array<String> names, Array<int> amounts)
	{
		static const String mods[] = { "ModLimit", "PowerMod", "BulkMod", "AgilityMod", "TechnicalMod", "SniperMod", "FirestormMod", "NanoMod", "DemonArtifacts" };
		for (int j = 0; j < names.Size(); j++)
			for (int m = 0; m < mods.Size(); m++)
				if (amounts[j] > 0 && EndsWith(names[j], mods[m])) return true;
		return false;
	}

	void Drop(PlayerPawn mo, int request, int flags, String cls)
	{
		Array<String> names;
		Array<int> amounts;
		if (request == stateRequest)
		{
			names.Copy(stateNames);
			amounts.Copy(stateAmounts);
		}
		stateNames.Clear();
		stateAmounts.Clear();
		stateRequest = 0;
		if (!mo || mo.health <= 0)
		{
			Tell("dropped", request, Refused, cls);
			return;
		}
		// The gun in Doom's hands: its live magazine and mods, and it leaves the hands.
		class<Weapon> wcls = WeaponFor(cls);
		let held = (flags & 0x200) && wcls ? Weapon(mo.FindInventory(wcls)) : null;
		if (held)
		{
			// Daggerfall's lines stay (DoomerfallGunCarry: material, enchantments, condition, name); the gun's live state
			// replaces the rest.
			Array<String> keepNames;
			Array<int> keepAmounts;
			for (int j = 0; j < names.Size(); j++)
			{
				class<DoomerfallGunCarry> c = names[j];   // null for any other class
				if (c && amounts[j] > 0) { keepNames.Push(names[j]); keepAmounts.Push(amounts[j]); }
			}
			names.Move(keepNames);
			amounts.Move(keepAmounts);
			String n = held.GetClassName();
			Array<Inventory> extras;
			for (Inventory i = mo.Inv; i; i = i.Inv)
			{
				if (i is "Weapon") continue;
				String name = i.GetClassName();
				if ((name.Length() <= n.Length() || name.Left(n.Length()) != n || EndsWith(name, "TypeWeapon")) && !DoomerfallGunMagicPools.IsState(name)) continue;
				extras.Push(i);
			}
			for (int j = 0; j < extras.Size(); j++)
			{
				let x = extras[j];
				if (!x) continue;
				String name = x.GetClassName();
				if (x.Amount > 0 && !EndsWith(name, "Selected")) { names.Push(name); amounts.Push(x.Amount); }
				mo.TakeInventory((class<Inventory>)(x.GetClass()), 0x7fffffff);
			}
			if (mo.player && mo.player.ReadyWeapon == held)
			{
				String deselectName = "RLDeselectionFunction";
				class<Inventory> deselect = deselectName;
				if (deselect) mo.GiveInventory(deselect, 1);
			}
			mo.TakeInventory((class<Inventory>)(held.GetClass()), 0x7fffffff);
		}
		String spawnName = cls;
		if (EndsWith(spawnName, "Modded")) spawnName = spawnName.Left(spawnName.Length() - 6);
		if (Modded(names, amounts))
		{
			class<Actor> modded = spawnName .. "Modded";
			if (modded) spawnName = spawnName .. "Modded";
		}
		class<Actor> spawnCls = spawnName;
		Actor pickup = spawnCls ? Actor.Spawn(spawnCls, mo.Vec3Angle(24, mo.angle, 32)) : null;
		if (!pickup)
		{
			Tell("dropped", request, Refused, cls);
			return;
		}
		pickup.bDropped = true;
		pickup.angle = mo.angle;
		pickup.vel = (Actor.AngleToVector(mo.angle, 4), 2) + mo.vel;
		String pools = "";
		for (int j = 0; j < names.Size(); j++)
		{
			// The gun's enchantment pools ride on the pickup as DoomerfallGunPool<k> carry tokens, so the take sends them
			// back (dd_items.cpp) and the gun returns with its pools as they were. The other enchantment lines are
			// Daggerfall's, sent again when the gun is drawn, so the pickup does not keep them.
			if (DoomerfallGunMagicPools.IsState(names[j]))
			{
				if (names[j].IndexOf("Pool") < 0 || amounts[j] <= 0) continue;
				names[j] = "DoomerfallGunPool" .. names[j].Mid(22);
				pools.AppendFormat(" %s=%d", names[j], amounts[j]);
			}
			class<Inventory> c = names[j];
			if (!c || amounts[j] <= 0) continue;
			let inv = pickup.GiveInventoryType(c);
			if (inv) inv.Amount = amounts[j];
		}
		DDLog.Debug(String.Format("dfg drop: %s as %s carrying %d state lines%s, pools:%s", cls, spawnName, names.Size(), held ? " (from Doom's hands)" : "", pools));
		Tell("dropped", request, Taken, spawnName);
	}

	static void Tell(String word, int request, int status, String cls)
	{
		EventHandler.SendNetworkEvent(String.Format("dfg_out:%s:%d:%d:%s", word, request, status, cls));
	}

	static bool EndsWith(String s, String tail)
	{
		return s.Length() >= tail.Length() && s.Mid(s.Length() - tail.Length()) == tail;
	}

	// The weapon a world pickup gives: the pickup itself (stock Doom), or DRLA's RL<Weapon>Pickup[Modded] naming.
	static class<Weapon> WeaponFor(String pickup)
	{
		class<Actor> c = pickup;
		class<Weapon> w = (class<Weapon>)(c);
		if (w) return w;
		String base = pickup;
		if (EndsWith(base, "PickupModded")) base = base.Left(base.Length() - 12);
		else if (EndsWith(base, "Pickup")) base = base.Left(base.Length() - 6);
		else return null;
		c = base;
		return (class<Weapon>)(c);
	}

	// The world pickup Daggerfall names a held gun by, or "" for a weapon that is not a gun Daggerfall can hold
	// (fists and other weapons with no pickup and no world sprite stay in Doom).
	static String PickupFor(Weapon w)
	{
		String n = w.GetClassName();
		class<Actor> p = n .. "Pickup";
		if (p) return n .. "Pickup";
		let def = GetDefaultByType((class<Actor>)(w.GetClass()));
		State s = def.SpawnState;
		if (s && s.sprite != Actor.GetSpriteIndex('TNT1')) return n;
		return "";
	}

	static void SetAmount(Actor mo, class<Inventory> c, int amount)
	{
		if (!c) return;
		if (amount <= 0) { mo.TakeInventory(c, 0x7fffffff); return; }
		let item = mo.FindInventory(c);
		if (!item)
		{
			mo.GiveInventory(c, 1);
			item = mo.FindInventory(c);
			if (!item) return;
		}
		item.Amount = amount;
	}

	// Takes one gun and its state away, reporting both to Daggerfall.
	static void Stash(Actor mo, Weapon w, int request, bool wasReady)
	{
		String n = w.GetClassName();
		Array<Inventory> extras;
		for (Inventory i = mo.Inv; i; i = i.Inv)
		{
			if (i is "Weapon") continue;
			String name = i.GetClassName();
			if ((name.Length() <= n.Length() || name.Left(n.Length()) != n) && !DoomerfallGunMagicPools.IsState(name)) continue; // and the gun's enchantment lines
			if (EndsWith(name, "TypeWeapon")) continue; // DRLA's weapon family token, shared by every pistol and so on.
			extras.Push(i);
		}
		for (int j = 0; j < extras.Size(); j++)
		{
			let x = extras[j];
			if (!x) continue;
			String name = x.GetClassName();
			if (x.Amount > 0 && !EndsWith(name, "Selected")) Tell("state", request, x.Amount, name);
			mo.TakeInventory((class<Inventory>)(x.GetClass()), 0x7fffffff);
		}
		if (wasReady)
		{
			String deselectName = "RLDeselectionFunction"; // What DRLA runs when a weapon is lowered. Looked up at run time.
			class<Inventory> deselect = deselectName;
			if (deselect) mo.GiveInventory(deselect, 1);
		}
		String pickup = PickupFor(w);
		mo.TakeInventory((class<Inventory>)(w.GetClass()), 0x7fffffff);
		Tell("stashed", request, 0, pickup);
	}

	void Equip(PlayerPawn mo, int request, int flags, String pickup)
	{
		class<Weapon> want = null;
		if (flags == 0 || flags == FlagSelect) want = WeaponFor(pickup);
		if (!mo || !mo.player || mo.health <= 0 || ((flags == 0 || flags == FlagSelect) && !want))
		{
			Tell("done", request, Refused, pickup);
			return;
		}
		Weapon ready = mo.player.ReadyWeapon;
		if (flags == FlagRefresh)
		{
			// Daggerfall changed the held gun's enchantment lines (DoomerfallGunMagic.zs); its live pools stay.
			for (int j = 0; request == stateRequest && j < stateNames.Size(); j++)
				{
				class<Inventory> c = stateNames[j];
				if (DoomerfallGunMagicPools.IsState(stateNames[j]) && stateNames[j].IndexOf("Pool") < 0) SetAmount(mo, c, stateAmounts[j]);
			}
			stateNames.Clear(); stateAmounts.Clear(); stateRequest = 0;
			Tell("done", request, Taken, "");
			return;
		}
		if (flags == FlagFist)
		{
			// Hotkey 1 is always the fist (owner, 2026-11-26). The active gun stays here, lowered, as for SELECT.
			class<Inventory> fist = (class<Inventory>)(Actor.GetReplacement("Fist")); // DRLA's RLFist replaces Fist.
			if (fist && !mo.FindInventory(fist)) mo.GiveInventory(fist, 1);
			let w = fist ? Weapon(mo.FindInventory(fist)) : null;
			if (w && w != ready) mo.player.PendingWeapon = w;
			Tell("done", request, w ? Taken : Refused, "");
			return;
		}
		if (flags == FlagSelect)
		{
			// The active gun is already here, perhaps lowered for the fists. Raise it.
			class<Weapon> held = WeaponFor(pickup);
			let w = held ? Weapon(mo.FindInventory(held)) : null;
			if (w && w != ready) mo.player.PendingWeapon = w;
			Tell("done", request, w ? Taken : Refused, pickup);
			return;
		}
		Array<Weapon> guns;
		for (Inventory i = mo.Inv; i; i = i.Inv)
		{
			let w = Weapon(i);
			if (w && PickupFor(w) != "") guns.Push(w);
		}
		bool kept = false;
		for (int j = 0; j < guns.Size(); j++)
		{
			let w = guns[j];
			if (!w) continue;
			if (flags == FlagAdopt && !kept && w == ready)
			{
				kept = true;
				Tell("kept", request, 0, PickupFor(w));
				continue;
			}
			Stash(mo, w, request, w == ready);
		}
		bool ok = flags != 0;
		if (want)
		{
			// Giving a weapon also gives its ammo. Put the ammo back as it was.
			let def = GetDefaultByType(want);
			class<Inventory> a1 = def.AmmoType1, a2 = def.AmmoType2;
			int n1 = a1 ? mo.CountInv(a1) : 0, n2 = a2 ? mo.CountInv(a2) : 0;
			mo.GiveInventory(want, 1);
			SetAmount(mo, a1, n1);
			if (a2 != a1) SetAmount(mo, a2, n2);
			SetAmount(mo, "DoomerfallGunMaterial", 0); // the held gun's material, if any, is one of its lines (dd_tint.cpp)
			if (request == stateRequest)
				for (int j = 0; j < stateNames.Size(); j++)
				{
					class<Inventory> c = stateNames[j];
					SetAmount(mo, c, stateAmounts[j]);
				}
			let w = Weapon(mo.FindInventory(want));
			if (w)
			{
				ok = true;
				mo.player.PendingWeapon = w;
				if (!mo.player.ReadyWeapon) mo.BringUpWeapon();
			}
		}
		// DRLA counts carried weapons. Doom now carries only the active gun.
		String limitName = "RLWeaponLimit"; // Looked up at run time: only DRLA has it.
		class<Inventory> limit = limitName;
		if (limit)
		{
			int held = 0;
			for (Inventory i = mo.Inv; i; i = i.Inv)
			{
				let w = Weapon(i);
				if (w && PickupFor(w) != "") held++;
			}
			SetAmount(mo, limit, held);
		}
		stateNames.Clear();
		stateAmounts.Clear();
		stateRequest = 0;
		Tell("done", request, ok ? Taken : Refused, pickup);
	}
}

// What a gun dropped from Daggerfall's inventory carries on Doom's floor, so taking it back gives the same gun
// (DoomerfallGunCarry.cs): Daggerfall's facts as token amounts. Only Daggerfall sets them; Doom keeps them on the pickup
// (the area record keeps a floor item's inventory) and sends them back with the take (dd_items.cpp).
class DoomerfallGunCarry : Inventory
{
	Default
	{
		Inventory.MaxAmount 0x7fffffff;
		+INVENTORY.UNDROPPABLE
		+INVENTORY.UNTOSSABLE
	}
}

// The gun's Daggerfall material as material + 1. The look label shows it (dd_look.cpp).
class DoomerfallGunMaterial : DoomerfallGunCarry { Default { Inventory.MaxAmount 16; } }
// One Daggerfall enchantment each, (type + 1) << 16 | param.
// A floor gun that carries one glows softly, so an enchanted gun can be spotted without aiming (goal enchantedguns 03,
// owner 2026-12-01). One look for every enchanted gun: a slow pale-violet pulse that also lights the sprite. It is a
// light attached to the pickup (saved with it, and attached again when the area record rebuilds it), so it costs
// nothing per tic. Only a floor item glows, never the player.
class DoomerfallGunEnchant : DoomerfallGunCarry
{
	override void AttachToOwner(Actor other)
	{
		Super.AttachToOwner(other);
		let floor = Inventory(other);
		if (!floor || floor.Owner) return;
		floor.A_AttachLight('DoomerfallEnchanted', DynamicLight.PulseLight, 0x9070FF, 32, 56, DynamicLight.LF_ATTENUATE, (0, 0, 12), 2.0);
		if (GetClassName() == 'DoomerfallGunEnchant0') DDLog.Debug(String.Format("dfg enchanted glow: %s at %.0f %.0f %.0f", floor.GetClassName(), floor.pos.x, floor.pos.y, floor.pos.z));
	}
}
class DoomerfallGunEnchant0 : DoomerfallGunEnchant {}
class DoomerfallGunEnchant1 : DoomerfallGunEnchant {}
class DoomerfallGunEnchant2 : DoomerfallGunEnchant {}
class DoomerfallGunEnchant3 : DoomerfallGunEnchant {}
class DoomerfallGunEnchant4 : DoomerfallGunEnchant {}
class DoomerfallGunEnchant5 : DoomerfallGunEnchant {}
class DoomerfallGunEnchant6 : DoomerfallGunEnchant {}
class DoomerfallGunEnchant7 : DoomerfallGunEnchant {}
class DoomerfallGunEnchant8 : DoomerfallGunEnchant {}
class DoomerfallGunEnchant9 : DoomerfallGunEnchant {}
// The gun's condition, current | max << 16.
class DoomerfallGunCondition : DoomerfallGunCarry {}
// The ammo tier the gun loads (DoomerfallDoomItem.SetAmmoTier), (type + 1) * 16 + tier.
class DoomerfallGunAmmoTier : DoomerfallGunCarry {}
// Enchantment k's live pool, as DoomerfallGunMagicPool<k> holds it (DoomerfallGunMagic.zs). Drop converts it.
class DoomerfallGunPool0 : DoomerfallGunCarry {}
class DoomerfallGunPool1 : DoomerfallGunCarry {}
class DoomerfallGunPool2 : DoomerfallGunCarry {}
class DoomerfallGunPool3 : DoomerfallGunCarry {}
class DoomerfallGunPool4 : DoomerfallGunCarry {}
class DoomerfallGunPool5 : DoomerfallGunCarry {}
class DoomerfallGunPool6 : DoomerfallGunCarry {}
class DoomerfallGunPool7 : DoomerfallGunCarry {}
// The gun's Daggerfall name, three UTF-8 bytes per token, first byte lowest. The look label shows it (dd_look.cpp).
class DoomerfallGunName0 : DoomerfallGunCarry {}
class DoomerfallGunName1 : DoomerfallGunCarry {}
class DoomerfallGunName2 : DoomerfallGunCarry {}
class DoomerfallGunName3 : DoomerfallGunCarry {}
class DoomerfallGunName4 : DoomerfallGunCarry {}
class DoomerfallGunName5 : DoomerfallGunCarry {}
class DoomerfallGunName6 : DoomerfallGunCarry {}
class DoomerfallGunName7 : DoomerfallGunCarry {}
class DoomerfallGunName8 : DoomerfallGunCarry {}
class DoomerfallGunName9 : DoomerfallGunCarry {}
class DoomerfallGunName10 : DoomerfallGunCarry {}
class DoomerfallGunName11 : DoomerfallGunCarry {}
class DoomerfallGunName12 : DoomerfallGunCarry {}
class DoomerfallGunName13 : DoomerfallGunCarry {}
class DoomerfallGunName14 : DoomerfallGunCarry {}
class DoomerfallGunName15 : DoomerfallGunCarry {}
